"""Prints one table from the CSV files that Locust saved."""
import csv
import sys

print(f"\n{'Test':<28}{'Users':>6}{'Pods':>6}{'Requests/s':>12}{'Average ms':>12}{'95% ms':>9}{'Failed':>8}")
for item in sys.argv[1:]:
    name, label, users, pods = item.split(":")
    with open(f"results/{name}_stats.csv", newline="") as f:
        row = next(r for r in csv.DictReader(f) if r["Name"] == "/api/generate")
    print(f"{label:<28}{users:>6}{pods:>6}{float(row['Requests/s']):>12.2f}"
          f"{float(row['Average Response Time']):>12.0f}{float(row['95%']):>9.0f}{row['Failure Count']:>8}")
print("\nOnly timetable requests are counted. 95% ms: 95 out of 100 requests were faster than this.")
