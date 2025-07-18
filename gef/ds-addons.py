# Utility functions for reverse engineering Nintendo DS ROMs
# TODO: List all addon functions
# TODO: Seperate hexdump tiles function for 8bpp?
# TODO: Dump Logs without colours

# DS Constants
DS_VRAM_A_BG = 0x06000000
DS_VRAM_B_BG = 0x06200000
DS_VRAM_A_OBJ = 0x06400000
DS_VRAM_B_OBJ = 0x06600000
DS_VRAM_LCDC = 0x06800000
DS_VRAM_END = {
    DS_VRAM_A_BG: 0x0607ffff,
    DS_VRAM_B_BG: 0x0621ffff,
    DS_VRAM_A_OBJ: 0x0643ffff,
    DS_VRAM_B_OBJ: 0x0661ffff,
    DS_VRAM_LCDC: 0x068a3fff,
}
DS_VRAM_STRING = {
    DS_VRAM_A_BG: 'Engine A, BG VRAM',
    DS_VRAM_B_BG: 'Engine B, BG VRAM',
    DS_VRAM_A_OBJ: 'Engine A, OBJ VRAM',
    DS_VRAM_B_OBJ: 'Engine B, OBJ VRAM',
    DS_VRAM_LCDC: 'LCDC-Mode-VRAM',
}
DS_VRAM_STRING_SHORT = {
    DS_VRAM_A_BG: 'abg',
    DS_VRAM_B_BG: 'bbg',
    DS_VRAM_A_OBJ: 'aobj',
    DS_VRAM_B_OBJ: 'bobj',
    DS_VRAM_LCDC: 'lcdc',
}
DS_PALETTES = {
    'abg':  '0x05000000',
    'bbg':  '0x05000400',
    'aobj': '0x05000200',
    'bobj': '0x05000600',
}

Color.colors |= {
    "black" : "\001\033[30m\002",
    "turquoise" : "\001\033[38;5;43m\002",
    "ochre" : "\001\033[38;5;100m\002",
    "lime" : "\001\033[38;5;190m\002",
    "orange" : "\001\033[38;5;214m\002",
    "rose" : "\001\033[38;5;225m\002",
    "violet" : "\001\033[38;5;91m\002",
}

class TrueColor():
    """24bit colours with truecolor terminal support"""
    @staticmethod
    def colorify_from_15bit(text: str, colorcode: int) -> str:
        return TrueColor.colorify(text,
            (colorcode & 0x1f) * 0xff // 0x1f,
            ((colorcode >> 5) & 0x1f) * 0xff // 0x1f,
            ((colorcode >> 10) & 0x1f) * 0xff // 0x1f
        )

    @staticmethod
    def colorify(text: str, red: int, green: int, blue: int) -> str:
        if (red < 0 or red > 255 or green < 0 or green > 255 or blue < 0 or blue > 255):
            err("The colour values can each only hold a value of 0-255")
            return
        if gef.config["gef.disable_color"]: return text
        return f'\001\033[38;2;{red};{green};{blue}m\002' + text + Color.colors["normal"]


@register
class ListBreakpointsWithName(GenericCommand):
    """List all current breakpoints.\nIf it is a named breakpoint, the name is also listed."""
    _cmdline_ = "bls"
    _syntax_  = f"{_cmdline_}"

    def do_invoke(self, argv) -> None:
        bps = gdb.breakpoints()
        if not bps:
            gef_print("No breakpoints set.")
            return

        print(Color.boldify(f" {'NUM':<3}\t{'Set':<3}\t{'Hit':<3}\t{'Location':<20}\tName"))
        for bp in filter(lambda bp: bp.type == gdb.BP_BREAKPOINT, bps):
            location = f'{bp.location:<20}';
            if location[0:3] == "*0x":
                location = Color.pinkify(location[1:])
            gef_print('\t'.join([
            f' {bp.number:<3}',
            f'{"*" if bp.enabled else "-":^3}',
            f'{bp.hit_count:>3}',
            location,
            bp.name if hasattr(bp, "name") else ""
            ]))

@register
class DS_VRAM_Addresses_BG_A(GenericFunction):
    """Engine A, BG-VRAM: 0x06000000 - 0x0607ffff"""
    _function_ = 'abg'
    _syntax_  = f'${_function_}([byteoffset])'
    _example_ = f'${_function_}(0x45)'

    def do_invoke(self, args: list) -> int:
        return self.arg_to_long(args, 0) + DS_VRAM_A_BG

@register
class DS_VRAM_Addresses_BG_B(GenericFunction):
    """Engine B, BG-VRAM: 0x06200000 - 0x0621ffff"""
    _function_ = 'bbg'
    _syntax_  = f'${_function_}([byteoffset])'
    _example_ = f'${_function_}(0x90)'

    def do_invoke(self, args: list) -> int:
        return self.arg_to_long(args, 0) + DS_VRAM_B_BG

@register
class DS_VRAM_Addresses_OBJ_A(GenericFunction):
    """Engine A, OBJ-VRAM: 0x06400000 - 0x0643ffff"""
    _function_ = 'aobj'
    _syntax_  = f'${_function_}([byteoffset])'
    _example_ = f'${_function_}(0x15)'

    def do_invoke(self, args: list) -> int:
        return self.arg_to_long(args, 0) + DS_VRAM_A_OBJ

@register
class DS_VRAM_Addresses_OBJ_B(GenericFunction):
    """Engine B, OBJ-VRAM: 0x06600000 - 0x0661ffff"""
    _function_ = 'bobj'
    _syntax_  = f'${_function_}([byteoffset])'
    _example_ = f'${_function_}(0x150)'

    def do_invoke(self, args: list) -> int:
        return self.arg_to_long(args, 0) + DS_VRAM_B_OBJ

@register
class DS_VRAM_Addresses_LCDC(GenericFunction):
    """LCDC-Mode-VRAM: 0x06800000 - 0x068a3fff"""
    _function_ = 'lcdc'
    _syntax_  = f'${_function_}([byteoffset])'
    _example_ = f'${_function_}(0x90000)'

    def do_invoke(self, args: list) -> int:
        return self.arg_to_long(args, 0) + DS_VRAM_LCDC

@register
class HexdumpTileCommand(HexdumpCommand):
    """Display pretty printed tiles at ADDRESS + 0x20 * TILESTEP offset steps with TILES_PER_LINE tiles per ROWS rows.
    Doesn't work with Bitmap modes.
    All parametres are saved after every invocation and used, if not specified afterwards."""
    _cmdline_ = "hexdump tile"
    _syntax_ = f'{_cmdline_} [ADDRESS] [-r ROWS] [-s TILESTEP] [-l TILES_PER_LINE]'
    _example_ = f'{_cmdline_} $abg() -r 2 -s 0x0 -l 8'

    def __init__(self) -> None:
        super().__init__()
        self.__last_target = '$abg()'
        self.__last_tiles_per_line = 8
        self.__last_tilestep = 0
        self.__last_rows = 0

    @only_if_gdb_running
    @parse_arguments({'address': ''}, {('--rows', '-r'): 0, ('--tilestep', '-s'): -1, ('--tiles_per_line', '-l'): 0})
    def do_invoke(self, _: list[str], **kwargs: Any) -> None:
        args: argparse.Namespace = kwargs['arguments']
        target = args.address or self.__last_target
        tiles_per_line = args.tiles_per_line or self.__last_tiles_per_line
        tilestep = args.tilestep if args.tilestep != -1 else self.__last_tilestep if args.address == '' else 0
        rows = args.rows or self.__last_rows or 2
        startaddr = align_address(parse_address(target) + tilestep * 0x20)

        vramsection = next((section for (section, section_end) in DS_VRAM_END.items() if section <= startaddr <= section_end), None)
        if vramsection:
            gef_print(f'{DS_VRAM_STRING[vramsection]}: {hex(vramsection)} - {hex(DS_VRAM_END[vramsection])}')

        self.__last_target = target
        self.__last_tiles_per_line = tiles_per_line
        self.__last_tilestep = tilestep
        if args.rows: self.__last_rows = rows
        gef_print('\n'.join(self._hexdump(startaddr, rows * tiles_per_line, tiles_per_line)))

    def _hexdump(self, startaddr: int, tilenum: int, tiles_per_line: int) -> list[str]:
        curaddr = startaddr
        lines: list[str] = [""]
        linenum = 0

        nibble_to_colour = [
            "black", "light_gray", "blue", "cyan",
            "turquoise", "green", "ochre", "lime",
            "yellow", "orange", "red", "rose",
            "pink", "violet", "normal", "gray",
        ]

        while tilenum > 0:
            jumpaddr = curaddr + linenum * 4
            current_tiles_per_line = tiles_per_line if tilenum > tiles_per_line else tilenum

            for tile in range(current_tiles_per_line):
                mem = gef.memory.read(jumpaddr, 4)
                mem = bytes(map(lambda b: ((b << 4) | (b >> 4)) & 0xff, mem)).hex()
                mem = ''.join([Color.colorify(c, nibble_to_colour[int(c, 16)]) for c in mem])
                lines[-1] += mem + ' '
                jumpaddr += 0x20
            lines.append("")
            
            linenum += 1
            if linenum == 8:
                linenum = 0
                for i in range(current_tiles_per_line):
                    lines[-1] += Color.underlinify(f'{curaddr:>08x}') + ' '
                    curaddr += 0x20
                lines.append("")
                tilenum -= tiles_per_line

        return lines
        
def hexdump_halfwords(startaddr: int, rows: int, entries_per_line: int, separator: str = ' ') -> list[str]:
    """Returns lines of a hexdump of halfwords, formatted similarily to hexdump byte."""
    rawbytes = gef.memory.read(startaddr, rows * entries_per_line * 2)
    halfwords = [struct.unpack(f'{gef.arch.endianness}h', rawbytes[i:i+2])[0] for i in range(0, len(rawbytes), 2)]
    formatted_halfwords = [TrueColor.colorify_from_15bit(f'{byte:0>4x}', byte) for byte in halfwords]
    lines = [f'{startaddr+offset*2:#x} {VERTICAL_LINE} {offset//entries_per_line:X}: ' + separator.join(formatted_halfwords[offset:offset+entries_per_line])
        for offset in range(0, entries_per_line * rows, entries_per_line)]
    return lines

@register
class HexdumpTileCommand(HexdumpCommand):
    """Display currently loaded palettes.
    A-BG:  0x05000000
    A-OBJ: 0x05000200
    B-BG:  0x05000400
    B-OBJ: 0x05000600
    If the terminal supports truecolor, they will be appropriately coloured."""
    _cmdline_ = "hexdump palette"
    _syntax_ = f'{_cmdline_} [abg | aobj | bbg | bobj]'
    _example_ = f'{_cmdline_} abg'

    def __init__(self) -> None:
        super().__init__()
        self.__last_section = "abg"

    @only_if_gdb_running
    @parse_arguments({"section": ""}, {})
    def do_invoke(self, _: list[str], **kwargs: Any) -> None:
        args: argparse.Namespace = kwargs["arguments"]
        section = args.section or self.__last_section
        if section not in DS_PALETTES.keys():
            err("Not a valid section!")
            return

        startaddr = align_address(parse_address(DS_PALETTES[section]))
        dumpstring = '\n'.join(hexdump_halfwords(startaddr, 0x10, 0x10, separator=''))
        sectionstring = next((sectionstring for (vramAddr, sectionstring) in DS_VRAM_STRING.items() if DS_VRAM_STRING_SHORT[vramAddr] == section), None)
        gef_print(sectionstring)
        gef_print(dumpstring)

