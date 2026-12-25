"""Exam timetable solver.

Exam scheduling is a graph colouring problem: every course is a node, two courses
are joined when they share a student group, and joined courses need different slots.
The solver builds many random timetables and keeps the best one.
"""
import random


def find_conflicts(courses):
    """For each course, list the other courses that share at least one group."""
    groups = [set(c["groups"]) for c in courses]
    return [
        [j for j in range(len(courses)) if j != i and groups[i] & groups[j]]
        for i in range(len(courses))
    ]


def build_one(conflicts, total_slots, slots_per_day, rng):
    """Build one random timetable. Returns the slot number of every course."""
    order = list(range(len(conflicts)))
    rng.shuffle(order)
    order.sort(key=lambda i: -len(conflicts[i]))  # hardest courses first
    placed = [None] * len(conflicts)
    load = [0] * total_slots
    for course in order:
        clash = [0] * total_slots
        busy_day = [0] * (total_slots // slots_per_day)
        for other in conflicts[course]:
            slot = placed[other]
            if slot is not None:
                clash[slot] += 1
                busy_day[slot // slots_per_day] += 1
        best = min(
            range(total_slots),
            key=lambda s: (clash[s], busy_day[s // slots_per_day], load[s], rng.random()),
        )
        placed[course] = best
        load[best] += 1
    return placed


def score(placed, conflicts, total_slots, slots_per_day):
    """Lower is better: (clashes, same-day papers, uneven slots)."""
    clashes = same_day = 0
    for i, others in enumerate(conflicts):
        for j in others:
            if j > i:
                if placed[i] == placed[j]:
                    clashes += 1
                elif placed[i] // slots_per_day == placed[j] // slots_per_day:
                    same_day += 1
    load = [0] * total_slots
    for slot in placed:
        load[slot] += 1
    return clashes, same_day, max(load) - min(load)


def solve(courses, days, slots_per_day, attempts, seed=None):
    rng = random.Random(seed)
    conflicts = find_conflicts(courses)
    total_slots = days * slots_per_day
    best = best_score = None
    for _ in range(attempts):
        placed = build_one(conflicts, total_slots, slots_per_day, rng)
        result = score(placed, conflicts, total_slots, slots_per_day)
        if best_score is None or result < best_score:
            best, best_score = placed, result
    exams = [
        {**course, "day": slot // slots_per_day + 1, "slot": slot % slots_per_day + 1}
        for course, slot in zip(courses, best)
    ]
    exams.sort(key=lambda e: (e["day"], e["slot"], e["code"]))
    return {"exams": exams, "clashes": best_score[0], "same_day": best_score[1]}
