def scan(requests, head, disk_size=200, direction="right"):
    total = 0
    left = [r for r in requests if r < head]
    right = [r for r in requests if r >= head]

    left.sort(reverse=True)
    right.sort()

    if direction == "right":
        order = right + ([disk_size - 1] if left else []) + left
    else:
        order = left + ([0] if right else []) + right

    print("\n")
    print("=" * 55)
    print(f"SCAN DISK SCHEDULING (Direction: {direction.upper()})")
    print("=" * 55)
    print(f"{'STEP':<10}{'HEAD MOVEMENT':<25}{'DISTANCE':>10}")
    print("-" * 55)

    for step, request in enumerate(order, start=1):
        movement = abs(head - request)
        total += movement
        print(f"{step:<10}{str(head) + ' - ' + str(request):<25}{movement:>10}")
        head = request

    print("-" * 55)
    print(f"{'':<10}{'TOTAL DISTANCE':<25}{total:>10}")
    print("=" * 55)


head = 50
requests = [82, 170, 43, 140, 24]
disk_size = 200

scan(requests, head, disk_size, direction="right")