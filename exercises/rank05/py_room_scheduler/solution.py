from typing import Any


def py_room_scheduler(meetings: list[list[int]]) -> dict[str, Any]:
    rooms: list[list[list[int]]] = []
    for m in sorted(meetings, key=lambda m: m[0]):
        for room in rooms:
            if room[-1][1] <= m[0]:
                room.append(m)
                break
        else:
            rooms.append([m])
    return {"total_rooms": len(rooms), "schedule": rooms}
