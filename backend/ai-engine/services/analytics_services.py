def student_performance(data):

    marks = data["marks"]

    avg = sum(marks) / len(marks)

    if avg > 75:
        level = "Excellent"
    elif avg > 50:
        level = "Average"
    else:
        level = "Needs Improvement"

    return {
        "average": avg,
        "performance": level
    }