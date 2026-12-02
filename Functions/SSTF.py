requests = [82, 170, 43, 140, 24]
head = 50

total_distance = 0
steps = []
remaining = requests.copy()
current_head = head

while remaining:
    closest = min(remaining, key=lambda x: (abs(x - current_head), x))
    distance = abs(closest - current_head)
    total_distance += distance
    steps.append((len(steps) + 1, f"{current_head} - {closest}", distance))
    current_head = closest
    remaining.remove(closest)

print("       SHORTEST SEEK TIME FIRST (SSTF)")
print("=" * 57)
print(f"{'STEP':<8} {'HEAD MOVEMENT':<35} {'DISTANCE':>12}")
print("-" * 57)

for step_num, movement, distance in steps:
    print(f"{step_num:<8} {movement:<35} {distance:>12}")

print("-" * 57)
print(f"{'':<8} {'TOTAL DISTANCE':<35} {total_distance:>12}")
print("=" * 57)