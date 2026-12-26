import logging
import re
import struct

from reccmp.types import EntityType, ImageId

logger = logging.getLogger("reccmpHooks")

_ATEXIT_THUNK_NAME = re.compile(r"^\$E\d+$")
_MOV_ECX_IMM32 = 0xB9
_JMP_REL32 = 0xE9
_PUSH_IMM32 = 0x68


def _read_thunk_target(binfile, addr: int) -> int | None:
    """Return the static's address if `addr` is `mov ecx, imm32; jmp rel32`."""
    try:
        code = binfile.read(addr, 10)
    except Exception:  # noqa: BLE001 - out of range / unmapped: just not a thunk
        return None
    if len(code) != 10 or code[0] != _MOV_ECX_IMM32 or code[5] != _JMP_REL32:
        return None
    return struct.unpack_from("<I", code, 1)[0]


def match_atexit_thunks(db, orig_bin, recomp_bin) -> None:
    """Pair `$E<n>` atexit thunks through the (already matched) static they destroy."""
    text = orig_bin.get_section_by_name(".text")
    text_bytes = bytes(text.view)
    text_base = text.virtual_address

    def find_orig_thunks(orig_static: int) -> list[int]:
        needle = bytes([_MOV_ECX_IMM32]) + struct.pack("<I", orig_static)
        hits = []
        pos = text_bytes.find(needle)
        while pos != -1:
            if pos + 5 < len(text_bytes) and text_bytes[pos + 5] == _JMP_REL32:
                hits.append(text_base + pos)
            pos = text_bytes.find(needle, pos + 1)
        return hits

    def is_pushed(orig_addr: int) -> bool:
        return text_bytes.find(bytes([_PUSH_IMM32]) + struct.pack("<I", orig_addr)) != -1

    matched = 0
    with db.batch() as batch:
        for ent in db.unmatched(ImageId.RECOMP):
            name = ent.get("name")
            if not name or not _ATEXIT_THUNK_NAME.match(name):
                continue

            recomp_static = _read_thunk_target(recomp_bin, ent.recomp_addr)
            if recomp_static is None:
                continue  # longer $E functions (arrays etc.) are not handled

            static_ent = db.get(ImageId.RECOMP, recomp_static)
            if static_ent is None or not static_ent.matched:
                continue

            hits = find_orig_thunks(static_ent.orig_addr)
            if len(hits) > 1:
                # A tail call `mov ecx, s; jmp method` looks the same; the thunk is the one pushed to atexit.
                hits = [h for h in hits if is_pushed(h)]
            if len(hits) != 1:
                logger.debug("atexit thunk %s @ 0x%x: %d orig candidates", name, ent.recomp_addr, len(hits))
                continue

            batch.match(hits[0], ent.recomp_addr)
            # Compiler-generated, keep it out of --nolib reports.
            batch.set(ImageId.ORIG, hits[0], type=EntityType.FUNCTION, library=True)
            matched += 1

    logger.info("reccmpHooks: matched %d atexit thunk(s)", matched)
