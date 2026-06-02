import pandas as pd
import psycopg2
import os


DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://bubblebytez:bubblebytez@localhost:5432/bubblebytez")
WAREHOUSE_URL = os.getenv("WAREHOUSE_URL", "postgresql://bubblebytez:bubblebytez@localhost:5432/warehouse")


def extract():

    conn = psycopg2.connect(DATABASE_URL)

    students = pd.read_sql("SELECT * FROM students", conn)

    attendance = pd.read_sql("SELECT * FROM attendance", conn)

    return students, attendance


def transform(students, attendance):

    attendance_rate = attendance.groupby("student_id").mean()

    df = students.merge(attendance_rate, on="student_id")

    return df


def load(df):

    warehouse = psycopg2.connect(WAREHOUSE_URL)

    df.to_sql("student_analytics", warehouse, if_exists="replace")


def run_pipeline():

    students, attendance = extract()

    transformed = transform(students, attendance)

    load(transformed)
