def fcfs(requests, head):
    total = 0

    print("\n          FIRST COME, FIRST SERVE (FCFS)")
    print("=" * 55)
    print(f"{'STEP':<10}{'HEAD MOVEMENT':<25}{'DISTANCE':>10}")
    print("-" * 55)

    for step, request in enumerate(requests, start=1):
        movement = abs(head - request)
        total += movement

        print(f"{step:<10}{str(head) + ' - ' + str(request):<25}{movement:>10}")

        head = request

    print("-" * 55)
    print(f"{'':<10}{'TOTAL DISTANCE':<25}{total:>10}")
    print("=" * 55)


head = 50

requests = [82, 170, 43, 140, 24]

fcfs(requests, head)
