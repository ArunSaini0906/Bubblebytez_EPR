from ortools.sat.python import cp_model


def generate_timetable(teachers, subjects, rooms, slots):

    model = cp_model.CpModel()

    schedule = {}

    for subject in subjects:
        for slot in slots:
            for room in rooms:

                schedule[(subject["id"], slot["id"], room["id"])] = model.NewBoolVar(
                    f"s_{subject['id']}_{slot['id']}_{room['id']}"
                )

    # Each subject assigned once
    for subject in subjects:

        model.Add(
            sum(
                schedule[(subject["id"], slot["id"], room["id"])]
                for slot in slots
                for room in rooms
            ) == 1
        )

    # Room constraint
    for slot in slots:
        for room in rooms:

            model.Add(
                sum(
                    schedule[(subject["id"], slot["id"], room["id"])]
                    for subject in subjects
                ) <= 1
            )

    solver = cp_model.CpSolver()

    status = solver.Solve(model)

    timetable = []

    if status == cp_model.OPTIMAL:

        for subject in subjects:
            for slot in slots:
                for room in rooms:

                    if solver.Value(schedule[(subject["id"], slot["id"], room["id"])]):

                        timetable.append({
                            "subject": subject["name"],
                            "slot": slot["name"],
                            "room": room["name"]
                        })

    return timetable