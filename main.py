# Entry for a make.fun contest.
"""Exact minimum set cover solver (make.fun entry).

Reads the sole /input/<id>.in file and writes answers to /output/<id>.out;
falls back to stdin/stdout for local runs. Input: T instances, each U M
followed by M subsets (k then k 0-based elements). Output per instance: the
minimum number of subsets covering all U elements, or -1 if impossible.

Method: bitmask reductions (dominated subsets, essential subsets, redundant
elements, connected components), then per component an iterative-deepening
search branching on the rarest uncovered element, pruned by gain and
incompatibility-packing lower bounds with memoised failures.
"""

import os
import sys

INPUT_SUFFIX = ".in"
OUTPUT_SUFFIX = ".out"


def drop_dominated(masks):
    """Drop empty/duplicate subsets and any subset contained in another."""
    unique = list({mask for mask in masks if mask})
    unique.sort(key=int.bit_count, reverse=True)
    kept = []
    for mask in unique:
        for bigger in kept:
            if mask & ~bigger == 0:
                break
        else:
            kept.append(mask)
    return kept


def reduce_instance(universe, masks):
    """Force essential subsets and drop redundant elements.

    Returns (forced_count, remaining_universe, masks) or None if some
    element is covered by no subset.
    """
    forced = 0
    while universe:
        # Coverer signature per element: bitmask over subset indices.
        signatures = [0] * 40
        for index, mask in enumerate(masks):
            bit = 1 << index
            rest = mask
            while rest:
                low = rest & -rest
                signatures[low.bit_length() - 1] |= bit
                rest ^= low

        essential = 0
        rest = universe
        while rest:
            low = rest & -rest
            signature = signatures[low.bit_length() - 1]
            if not signature:
                return None
            if signature & (signature - 1) == 0:
                essential |= signature
            rest ^= low

        if essential:
            covered = 0
            rest = essential
            while rest:
                low = rest & -rest
                covered |= masks[low.bit_length() - 1]
                rest ^= low
            forced += essential.bit_count()
            universe &= ~covered
            if not universe:
                return forced, 0, []
            masks = drop_dominated([mask & universe for mask in masks])
            continue

        # Elements with identical coverer sets: keep only one of them.
        seen = set()
        redundant = 0
        rest = universe
        while rest:
            low = rest & -rest
            signature = signatures[low.bit_length() - 1]
            if signature in seen:
                redundant |= low
            else:
                seen.add(signature)
            rest ^= low

        if redundant:
            universe &= ~redundant
            if not universe:
                return forced, 0, []
            masks = drop_dominated([mask & universe for mask in masks])
            continue

        break

    return forced, universe, masks


def split_components(universe, masks):
    """Split the universe into components linked by shared subsets."""
    conflicts = [0] * 40
    for mask in masks:
        rest = mask
        while rest:
            low = rest & -rest
            conflicts[low.bit_length() - 1] |= mask
            rest ^= low

    components = []
    remaining = universe
    while remaining:
        seed = remaining & -remaining
        component = seed
        frontier = seed
        while frontier:
            low = frontier & -frontier
            frontier ^= low
            added = conflicts[low.bit_length() - 1] & remaining & ~component
            component |= added
            frontier |= added
        components.append(component)
        remaining &= ~component
    return components


def solve_component(component, masks):
    """Exact minimum cover of one connected component."""
    # Renumber elements by ascending coverer frequency: the lowest set bit
    # of the uncovered mask is then always a rarest uncovered element, which
    # is both the branch element and the first packing element.
    frequency = [0] * 40
    for mask in masks:
        rest = mask
        while rest:
            low = rest & -rest
            frequency[low.bit_length() - 1] += 1
            rest ^= low

    elements = []
    rest = component
    while rest:
        low = rest & -rest
        elements.append(low.bit_length() - 1)
        rest ^= low
    elements.sort(key=frequency.__getitem__)

    translation = [0] * 40
    for new_index, element in enumerate(elements):
        translation[element] = 1 << new_index

    translated = []
    for mask in masks:
        new_mask = 0
        rest = mask
        while rest:
            low = rest & -rest
            new_mask |= translation[low.bit_length() - 1]
            rest ^= low
        translated.append(new_mask)

    count = len(elements)
    full = (1 << count) - 1
    by_element_lists = [[] for _ in range(count)]
    conflicts = [0] * count
    for mask in translated:
        rest = mask
        while rest:
            low = rest & -rest
            element = low.bit_length() - 1
            by_element_lists[element].append(mask)
            conflicts[element] |= mask
            rest ^= low
    for options in by_element_lists:
        options.sort(key=int.bit_count, reverse=True)
    by_element = tuple(tuple(options) for options in by_element_lists)
    conflicts = tuple(conflicts)
    packing2 = tuple(
        (1 << element, conflicts[element])
        for element in sorted(range(count), key=lambda e: conflicts[e].bit_count())
    )
    max_size = max(mask.bit_count() for mask in translated)

    # Greedy cover: an upper bound on the optimum.
    uncovered = full
    upper = 0
    while uncovered:
        best_mask = 0
        best_gain = 0
        for mask in translated:
            gain = (mask & uncovered).bit_count()
            if gain > best_gain:
                best_gain = gain
                best_mask = mask
        uncovered &= ~best_mask
        upper += 1

    # Root lower bound: gain bound and incompatibility packing bound.
    remaining = full
    packed = 0
    while remaining:
        low = remaining & -remaining
        packed += 1
        remaining &= ~conflicts[low.bit_length() - 1]
    lower = max((count + max_size - 1) // max_size, packed)
    if lower >= upper:
        return upper

    failed = {}

    def can_cover(
        value,
        slots,
        conflicts=conflicts,
        by_element=by_element,
        packing2=packing2,
        max_size=max_size,
        failed=failed,
        failed_get=failed.get,
    ):
        if failed_get(value, -1) >= slots:
            return False
        if not value:
            return True
        if slots == 1:
            element = (value & -value).bit_length() - 1
            for mask in by_element[element]:
                if mask & value == value:
                    return True
            failed[value] = 1
            return False
        if value.bit_count() > max_size * slots:
            failed[value] = slots
            return False

        # Packing bound, rarest elements first, with early exit.
        remaining = value
        packed = 0
        while remaining:
            low = remaining & -remaining
            packed += 1
            if packed > slots:
                failed[value] = slots
                return False
            remaining &= ~conflicts[low.bit_length() - 1]

        if packed == slots:
            # Second packing in ascending conflict-size order.
            remaining = value
            packed = 0
            for bit, conflict in packing2:
                if remaining & bit:
                    packed += 1
                    if packed > slots:
                        failed[value] = slots
                        return False
                    remaining &= ~conflict
                    if not remaining:
                        break

        element = (value & -value).bit_length() - 1
        options = [value & ~mask for mask in by_element[element]]
        options.sort(key=int.bit_count)
        next_slots = slots - 1
        for next_value in options:
            if can_cover(next_value, next_slots):
                return True
        failed[value] = slots
        return False

    for limit in range(lower, upper):
        if can_cover(full, limit):
            return limit
    return upper


def solve_instance(universe_size, masks):
    full = (1 << universe_size) - 1
    covered = 0
    for mask in masks:
        covered |= mask
    if covered != full:
        return -1

    reduced = reduce_instance(full, drop_dominated(masks))
    if reduced is None:
        return -1
    forced, universe, masks = reduced
    if not universe:
        return forced

    answer = forced
    for component in split_components(universe, masks):
        part_masks = [mask for mask in masks if mask & component]
        answer += solve_component(component, part_masks)
    return answer


def solve(data):
    values = iter(map(int, data.split()))
    answers = []
    for _ in range(next(values)):
        universe_size = next(values)
        masks = []
        for _ in range(next(values)):
            mask = 0
            for _ in range(next(values)):
                mask |= 1 << next(values)
            masks.append(mask)
        answers.append(str(solve_instance(universe_size, masks)))
    return "\n".join(answers) + "\n"


def main():
    try:
        names = sorted(name for name in os.listdir("/input") if name.endswith(INPUT_SUFFIX))
    except OSError:
        names = []

    if len(names) == 1:
        with open(os.path.join("/input", names[0]), "rb") as handle:
            result = solve(handle.read())
        os.makedirs("/output", exist_ok=True)
        output = os.path.join("/output", names[0][:-3] + OUTPUT_SUFFIX)
        with open(output, "w", encoding="ascii") as handle:
            handle.write(result)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
# End of entry.
# Revision alpha.
# Revision beta.
