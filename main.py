import random

class Chip8:
    def __init__(self):
        self.screen = [[0] * 64 for _ in range(32)]
        self.pc = 0
        self.sp = 0
        self.stack = [0] * 16
        self.memory = [0] * 4096
        self.V = [0] * 16
        self.VF = False
        self.I  = 0
        self.DT = 0
        self.keys = {
        }

    def decode(self, opcode):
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
        elif (opcode & 0xF000) == 0x3000:
            x = (opcode & 0x0F00) >> 8
            nn = opcode & 0x00FF
            if self.V[x] != nn:
                self.pc += 2
        elif (opcode & 0xF00F) == 0x5000:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            if self.V[x] == self.V[y]:
                self.pc += 2
        elif (opcode & 0xF000) == 0x6000:
            x = opcode & 0x0F00
            kk = opcode & 0x00FF
            self.V[x] = kk
        elif (opcode & 0xF000) == 0x7000:
            x = opcode & 0x0F00
            kk = opcode & 0x00FF
            self.V[x] += kk
        elif (opcode & 0xF00F) == 0x8000:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            self.V[x] = self.V[y]
        elif (opcode & 0xF00F) == 0x8001:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            if self.V[x] or self.V[y]:
                self.V[x] = 1
            else:
                self.V[x] = 0
        elif (opcode & 0xF00F) == 0x8002:
            if self.V[x] == self.V[y]:
                self.V[x] = 1
            else:
                self.V[x] = 0
        elif (opcode & 0xF00F) == 0x8003:
            if self.V[x] ^ self.V[y]:
                self.V[x] = 1
            else:
                self.V[x] = 0
        elif (opcode & 0xF00F) == 0x8004:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            result = self.V[x] + self.V[y]
            if result > 255:
                self.VF = True
                self.V[x] = result & 0x00FF
            else:
                self.VF = False
                self.V[x] = result
        elif (opcode & 0xF00F) == 0x8005:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            self.V[x] = self.V[x] - self.V[y]
            if self.V[x] > self.V[y]:
                self.VF = True
            else:
                self.VF = False
        elif (opcode & 0xF00F) == 0x8006:
            x = opcode & 0x0F00
            xl = x >> 1 # random quick variable
            self.V[x] = xl
            lsb = x & 1
            if lsb == 1:
                self.VF = True
            else:
                self.VF = False
            self.V[x] /= 2
        elif (opcode & 0xF00F) == 0x8007:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            if self.V[y] > self.V[x]:
                self.VF = True
            else:
                self.VF = False
            self.V[x] = self.V[y] - self.V[x]
        elif (opcode & 0xF00F) == 0x800E:
            bit_width = 8
            msb = (self.V[x] >> (bit_width - 1)) & 1
            if msb:
                self.VF = True
            else:
                self.VF = False
            self.V[x] *= 2
        elif (opcode & 0xF000) == 0x9000:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            if x != y:
                self.pc += 2
        elif (opcode & 0xF000) == 0xA000:
            nnn = opcode & 0x0FFF
            self.I = nnn
        elif (opcode & 0xF000) == 0xB000:
            nnn = opcode & 0x0FFF
            self.pc = self.V[0] + nnn
        elif (opcode & 0xF000) == 0xC000:
            x = opcode & 0x0F00
            kk = opcode & 0x00FF
            r = random.randrange(0, 255)
            if bytes(kk) == bytes(r):
                self.V[x] = 1
            else:
                self.V[x] = 0
        elif (opcode & 0xF000) == 0xD000:
            x = opcode & 0x0F00
            y = opcode & 0x00F0
            nibble = opcode & 0x000F
            keep_setting_vf = True
            for i in range(self.memory[self.I], nibble):
                self.screen[x][y] = self.memory[self.I]
                if self.screen[x][y] ^ i and keep_setting_vf:
                    self.VF = True
                    keep_setting_vf = False
        elif (opcode & 0xF0FF) == 0xE09E:
            pass # i haven't figured out the keyboard yet
        elif (opcode & 0xF0FF) == 0xE0A1:
            pass # i haven't figured out the keyboard yet
        elif (opcode & 0xF0FF) == 0xF007:
            x = opcode & 0x0F00
            self.V[x] = self.DT
        elif (opcode & 0xF0FF) == 0xF00A:
            x = opcode & 0x0F00
            # still no keyboard
        elif (opcode & 0xF0FF) == 0xF015:
            x = opcode & 0x0F00
            self.DT = self.V[x]
        elif (opcode & 0xF0FF) == 0xF018:
            x = opcode & 0x0F00
            self.ST = self.V[x]
        elif (opcode & 0xF0FF) == 0xF01E:
            x = opcode & 0x0F00
            self.I += self.V[x]
        elif (opcode & 0xF0FF) == 0xF029:
            pass # no full display
        elif (opcode & 0xF0FF) == 0xF033:
            x = opcode & 0x0F00
            num = self.V[x]
            self.memory[self.I] = num[0]
def main():
    chip8 = Chip8()
    chip8.decode(0x00E0)
    print("Hello, World!")