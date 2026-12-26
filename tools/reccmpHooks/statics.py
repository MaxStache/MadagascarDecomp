import logging

from reccmp.types import EntityType, ImageId

logger = logging.getLogger("reccmpHooks")


def match_static_variables(db) -> None:
    """reccmp's version compares the parent's mangled symbol against
    "<var>___<friendly function name>", which never matches. Use the friendly name."""
    # (var name, friendly function name) -> recomp addrs
    recomp_index: dict[tuple[str, str], list[int]] = {}
    for ent in db.unmatched(ImageId.RECOMP):
        symbol = ent.get("symbol")
        if ent.get("type") not in (None, EntityType.DATA) or not symbol or "___" not in symbol:
            continue
        var, func = symbol.split("___", 1)
        recomp_index.setdefault((var, func), []).append(ent.recomp_addr)

    matched = 0
    with db.batch() as batch:
        for ent in db.unmatched(ImageId.ORIG):
            if not ent.get("static_var"):
                continue
            var = (ent.get("name") or "").rsplit("::", 1)[-1]
            parent = db.get(ImageId.ORIG, ent.get("parent_function") or -1)
            if not var or parent is None or not parent.matched:
                continue

            func_names = {n for n in (parent.get("name"), parent.best_name()) if n}
            candidates = {a for f in func_names for a in recomp_index.get((var, f), [])}
            if len(candidates) != 1:
                logger.debug("static %s in %s: %d recomp candidates", var, func_names, len(candidates))
                continue

            batch.match(ent.orig_addr, candidates.pop())
            matched += 1

    logger.info("reccmpHooks: matched %d static variable(s)", matched)
