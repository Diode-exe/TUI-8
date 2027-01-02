import random
import shutil
import time
import sys
import json
from pynput import keyboard

FRAME_TIME = 1.0 / 60.0  # 60 Hz frame (~16.67 ms)

class Chip8:
    def __init__(self):
        self.screen = [[0] * 64 for _ in range(32)]
        self.pc = 0x200
        self.sp = 0
        self.stack = [0] * 16
        self.memory = [0] * 4096
        self.V = [0] * 16
        self.VF = False
        self.I  = 0
        self.DT = 0
        self.ST = 0
        self.rom = []
        self.held_keys = set()
        self.frame_count = 0
        self.draw_flag = False
        self.waiting_for_key = False
        self.where_store_key = None # this is used when we wait on a keypress and store it
        self.opcode = 0
        self.filename = None
        self.enter_key_pressed = False

        # Populate this with populate_keys().
        self.keys = {}

        self.font_set = [
            0xF0, 0x90, 0x90, 0x90, 0xF0, # 0
            0x20, 0x60, 0x20, 0x20, 0x70, # 1
            0xF0, 0x10, 0xF0, 0x80, 0xF0, # 2
            0xF0, 0x10, 0xF0, 0x10, 0xF0, # 3
            0x90, 0x90, 0xF0, 0x10, 0x10, # 4
            0xF0, 0x80, 0xF0, 0x10, 0xF0, # 5
            0xF0, 0x80, 0xF0, 0x90, 0xF0, # 6
            0xF0, 0x10, 0x20, 0x40, 0x40, # 7
            0xF0, 0x90, 0xF0, 0x90, 0xF0, # 8
            0xF0, 0x90, 0xF0, 0x10, 0xF0, # 9
            0xF0, 0x90, 0xF0, 0x90, 0x90, # A
            0xE0, 0x90, 0xE0, 0x90, 0xE0, # B
            0xF0, 0x80, 0x80, 0x80, 0xF0, # C
            0xE0, 0x90, 0x90, 0x90, 0xE0, # D
            0xF0, 0x80, 0xF0, 0x80, 0xF0, # E
            0xF0, 0x80, 0xF0, 0x80, 0x80  # F
        ]
        for i, byte in enumerate(self.font_set):
            self.memory[i] = byte

    def on_press(self, key):
        if key == keyboard.Key.enter:
            self.enter_key_pressed = True
        chip_key = self.chip_key(key)
        if chip_key is not None:
            self.held_keys.add(chip_key)

    def on_release(self, key):
        if key == keyboard.Key.enter:
            self.enter_key_pressed = False
        chip_key = self.chip_key(key)
        if chip_key is not None:
            self.held_keys.discard(chip_key)
        if key == keyboard.Key.esc:
            return False  # Stop listener

    def chip_key(self, key):
        char = getattr(key, "char", None)
        if char is None:
            return None
        return self.keys.get(char.casefold())

    def decode(self):
        # match opcode:
        #     case 0x00E0:
        #         for y in range(32):
        #             for x in range(64):
        #                 self.screen[y][x] = 0
        #     case 0x00EE:
        #         self.pc = self.stack[self.sp]
        #         self.sp -= 1
        #     case 1 << address:
        #         self.pc = address
        if self.waiting_for_key:
            held_keys = tuple(self.held_keys)
            if not held_keys:
                return
            self.waiting_for_key = False
            self.V[self.where_store_key] = held_keys[0]
            self.where_store_key = None
            return
        opcode = (self.memory[self.pc] << 8) | self.memory[self.pc + 1]
        self.opcode = opcode # we just want to expose it to other functions and stuff
        self.pc += 2
        # print(f"{opcode:04X}")
        if opcode & 0xFFFF == 0x00E0:
            for y in range(32):
                for x in range(64):
                    self.screen[y][x] = 0
        elif opcode & 0xFFFF == 0x00EE:
            self.pc = self.stack[self.sp]
            self.sp -= 1
        elif (opcode & 0xF000) == 0x1000:
            address = opcode & 0x0FFF
            self.pc = address
        elif (opcode & 0xF000) == 0x2000:
            self.sp += 1
            self.stack[self.sp] = self.pc
            self.pc = opcode & 0x0FFF
        elif (opcode & 0xF000) == 0x3000:
            x = (opcode & 0x0F00) >> 8
            nn = opcode & 0x00FF
            if self.V[x] == nn:
                self.pc += 2
        elif (opcode & 0xF000) == 0x4000:
            x = (opcode & 0x0F00) >> 8
            nn = opcode & 0x00FF
            if self.V[x] != nn:
                self.pc += 2
        elif (opcode & 0xF00F) == 0x5000 and (opcode & 0x000F) == 0x0:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            if self.V[x] == self.V[y]:
                self.pc += 2
        elif (opcode & 0xF000) == 0x6000:
            x = (opcode & 0x0F00) >> 8
            kk = opcode & 0x00FF
            self.V[x] = kk
        elif (opcode & 0xF000) == 0x7000:
            x = (opcode & 0x0F00) >> 8
            kk = opcode & 0x00FF
            res = self.V[x] + kk
            res &= 0xFF
            self.V[x] = res
        elif (opcode & 0xF00F) == 0x8000:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            self.V[x] = self.V[y]
        elif (opcode & 0xF00F) == 0x8001:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            self.V[x] |= self.V[y]
            self.V[x] &= 0xFF
        elif (opcode & 0xF00F) == 0x8002:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            self.V[x] &= self.V[y]
            self.V[x] &= 0xFF
        elif (opcode & 0xF00F) == 0x8003:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            self.V[x] ^= self.V[y]
            self.V[x] &= 0xFF
        elif (opcode & 0xF00F) == 0x8004:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            result = self.V[x] + self.V[y]
            if result > 255:
                self.V[15] = 1
                self.V[x] = result & 0x00FF
            else:
                self.V[15] = 0
                self.V[x] = result
        elif (opcode & 0xF00F) == 0x8005:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            res = self.V[x] - self.V[y]
            if self.V[x] > self.V[y]:
                self.V[15] = 1
            else:
                self.V[15] = 0
            self.V[x] = res & 0xFF
        elif (opcode & 0xF00F) == 0x8006:
            x = (opcode & 0x0F00) >> 8
            value = self.V[x]
            self.V[x] = value >> 1
            self.V[15] = value & 1
        elif (opcode & 0xF00F) == 0x8007:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            if self.V[y] > self.V[x]:
                self.V[15] = 1
            else:
                self.V[15] = 0
            self.V[x] = self.V[y] - self.V[x]
        elif (opcode & 0xF00F) == 0x800E:
            x = (opcode & 0x0F00) >> 8
            bit_width = 8
            msb = (self.V[x] >> (bit_width - 1)) & 1
            if msb:
                self.V[15] = 1
            else:
                self.V[15] = 0
            self.V[x] = (self.V[x] * 2) & 0xFF
        elif (opcode & 0xF00F) == 0x9000:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            if self.V[x] != self.V[y]:
                self.pc += 2
        elif (opcode & 0xF000) == 0xA000:
            nnn = opcode & 0x0FFF
            self.I = nnn
        elif (opcode & 0xF000) == 0xB000:
            nnn = opcode & 0x0FFF
            self.pc = self.V[0] + nnn
        elif (opcode & 0xF000) == 0xC000:
            x = (opcode & 0x0F00) >> 8
            kk = opcode & 0x00FF
            r = random.randrange(0, 256)
            self.V[x] = kk & r
        elif (opcode & 0xF000) == 0xD000:
            x = (opcode & 0x0F00) >> 8
            y = (opcode & 0x00F0) >> 4
            start_x = self.V[x] % 64
            start_y = self.V[y] % 32
            self.V[15] = 0
            nibble = opcode & 0x000F
            for row in range(nibble):
                screen_y = start_y + row
                if screen_y >= 32:
                    break
                sprite = self.memory[self.I + row]
                for column in range(8):
                    screen_x = start_x + column
                    if screen_x >= 64:
                        break
                    pixel = (sprite >> (7 - column)) & 1
                    if pixel and self.screen[screen_y][screen_x]:
                        self.V[15] = 1
                    self.screen[screen_y][screen_x] ^= pixel
            self.draw_flag = True
        elif (opcode & 0xF0FF) == 0xE09E:
            x = (opcode & 0x0F00) >> 8
            if self.V[x] in self.held_keys:
                self.pc += 2
        elif (opcode & 0xF0FF) == 0xE0A1:
            x = (opcode & 0x0F00) >> 8
            if self.V[x] not in self.held_keys:
                self.pc += 2
        elif (opcode & 0xF0FF) == 0xF007:
            x = (opcode & 0x0F00) >> 8
            self.V[x] = self.DT
        elif (opcode & 0xF0FF) == 0xF00A:
            self.where_store_key = (opcode & 0x0F00) >> 8
            self.waiting_for_key = True
        elif (opcode & 0xF0FF) == 0xF015:
            x = (opcode & 0x0F00) >> 8
            self.DT = self.V[x]
        elif (opcode & 0xF0FF) == 0xF018:
            x = (opcode & 0x0F00) >> 8
            self.ST = self.V[x]
        elif (opcode & 0xF0FF) == 0xF01E:
            x = (opcode & 0x0F00) >> 8
            self.I += self.V[x]
        elif (opcode & 0xF0FF) == 0xF029:
            x = (opcode & 0x0F00) >> 8
            self.I = self.V[x] * 5  # Each font sprite is 5 bytes
        elif (opcode & 0xF0FF) == 0xF033:
            x = (opcode & 0x0F00) >> 8
            num = self.V[x]
            self.memory[self.I] = num // 100
            self.memory[self.I + 1] = (num // 10) % 10
            self.memory[self.I + 2] = num % 10
        elif (opcode & 0xF0FF) == 0xF055:
            x = (opcode & 0x0F00) >> 8
            for i in range(x + 1):
                self.memory[self.I + i] = self.V[i]
        elif (opcode & 0xF0FF) == 0xF065:
            x = (opcode & 0x0F00) >> 8
            for i in range(x + 1):
                self.V[i] = self.memory[self.I + i]
        else:
            print(f"Unknown opcode: {opcode:04X}")

    def draw(self):
        frame = '\n'.join(''.join('█' if pixel else ' ' for pixel in row) for row in self.screen)
        frame += f" File: {self.filename} "
        frame += f"Opcode: {self.opcode:04X} "
        frame += f"Keys: {' '.join(f'{key:X}' for key in sorted(self.held_keys))}"
        print('\x1b[H' + frame, end='', flush=True)
        # print(self.held_keys)

    def load(self, filename):
        self.filename = filename
        try:
            with open(filename, "rb") as f:
                rom = f.read()
                for i, byte in enumerate(rom):
                    self.memory[0x200 + i] = byte
        except FileNotFoundError:
            print(f"{filename} not found!")
            sys.exit(1)

    def populate_keys(self, profile_to_load):
        with open("profiles.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            try:
                profiles = data["profiles"]
                for profile in profiles.items():
                    if profile[0] == profile_to_load:
                        configured_keys = profile[1]["keys"]
                        break
                if not configured_keys:
                    # this will trigger the UnboundLocalError and exit with msg about no matching profiles
                    pass
            except KeyError as e:
                print(f"Something is wrong with the JSON file, {e}")
                sys.exit(1)
            except UnboundLocalError:
                # configured_keys is probably None, what probably happened is that no profile matched
                print(f"Profile to load {profile_to_load} does not match any saved profiles.")
                sys.exit(1)
            except Exception as e: # pylint: disable=W0718
                print(f"Unexpected error: {e}")
                sys.exit(1)
            for key, value in configured_keys.items():
                if not isinstance(key, str) or len(key) != 1:
                    raise ValueError(f"Invalid key in keys.json: {key!r}")
                if isinstance(value, str):
                    value = int(value, 0)
                if not isinstance(value, int) or not 0 <= value <= 0xF:
                    raise ValueError(f"Invalid CHIP-8 key value for {key!r}: {value!r}")
                self.keys[key.casefold()] = value

def main():
    chip8 = Chip8()
    listener = keyboard.Listener(on_press=chip8.on_press, on_release=chip8.on_release)
    listener.start()
    # while keyboard.Key.enter not in chip8.held_keys:
    #     time.sleep(0.1)
    filename = "PONG.ch8"
    if shutil.get_terminal_size().columns < 64 or shutil.get_terminal_size().lines < 32:
        print(f"Terminal size too small for CHIP-8 display. Must be at least 64x32. Current size: {shutil.get_terminal_size().columns}x{shutil.get_terminal_size().lines}")
        return
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    chip8.populate_keys(filename)
    chip8.load(filename)
    while True:
        frame_start = time.perf_counter()
        for _ in range(9): # do 9 instructions before doing anything else
            chip8.decode()
        if chip8.DT > 0:
            chip8.DT -= 1
        if chip8.ST > 0:
            chip8.ST -= 1
        if chip8.draw_flag:
            chip8.draw()
        # track how long the instructions took and then sleep for the remaining time
        elapsed = time.perf_counter() - frame_start
        remaining = FRAME_TIME - elapsed
        if remaining > 0:
            time.sleep(remaining)

if __name__ == "__main__":
    main()
