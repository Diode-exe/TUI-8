class Chip8:
    def __init__(self):
        self.screen = [[0] * 64 for _ in range(32)]
        self.pc = 0
        self.sp = 0
        self.stack = [0] * 16

    def decode(self, opcode):
        match opcode:
            case 0x00E0:
                for y in range(32):
                    for x in range(64):
                        self.screen[y][x] = 0
            case 0x00EE:
                self.pc = self.stack[self.sp]
                self.sp -= 1

def main():
    chip8 = Chip8()
    chip8.decode(0x00E0)
    print("Hello, World!")