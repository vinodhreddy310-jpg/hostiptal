import csv
import json
import os
from datetime import datetime

# ---------------------------
# GLOBAL DATA
# ---------------------------
patients = {}          # {id: {"name": ..., "diagnosis": ..., "medications": [...]}}
appointments = []      # list of (date, time, doctor, patient_id)
AUDIT_FILE = "audit.log"
BACKUP_FILE = "backup.json"
PATIENTS_CSV = "patients.csv"


# ---------------------------
# SETUP & LOGGING
# ---------------------------
# Ensure audit.log exists and add a start line if newly created
if not os.path.exists(AUDIT_FILE):
    with open(AUDIT_FILE, "w") as f:
        f.write("=== Audit Log Started ===\n")

def log_action(action):
    """Write a timestamped action to the audit log."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(AUDIT_FILE, "a") as f:
        f.write(f"[{timestamp}] {action}\n")


# ---------------------------
# LOAD PATIENTS FROM CSV
# ---------------------------
def load_patients():
    """Load patient records from patients.csv if present."""
    if not os.path.exists(PATIENTS_CSV):
        print(f"{PATIENTS_CSV} not found. Starting with no patients.")
        return

    try:
        with open(PATIENTS_CSV, newline="") as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) < 4:
                    # Skip malformed rows
                    continue
                pid, name, diag, meds = row
                patients[pid] = {
                    "name": name,
                    "diagnosis": diag,
                    "medications": meds.split(";") if meds else []
                }
        print("Patients loaded successfully.")
    except Exception as e:
        print("Error loading patients:", e)


# ---------------------------
# BACKUP TO JSON
# ---------------------------
def backup_records():
    """Backup current patients and appointments to JSON."""
    try:
        with open(BACKUP_FILE, "w") as f:
            json.dump({"patients": patients, "appointments": appointments}, f)
        log_action("Backup created")
        print("Backup saved.")
    except Exception as e:
        print("Error: Failed to save backup.", e)


def load_backup():
    """Try loading from a backup file, recover if corrupted."""
    if not os.path.exists(BACKUP_FILE):
        print("No backup file to load.")
        return

    try:
        with open(BACKUP_FILE) as f:
            data = json.load(f)
            loaded_patients = data.get("patients", {})
            loaded_appts = data.get("appointments", [])
            # Basic structure check
            if isinstance(loaded_patients, dict) and isinstance(loaded_appts, list):
                patients.update(loaded_patients)
                appointments.extend(loaded_appts)
                print("Backup loaded successfully.")
            else:
                raise ValueError("Unexpected backup format.")
    except Exception as e:
        print("Backup file corrupted or invalid:", e)
        # Optionally rename corrupted backup for manual inspection
        corrupted_name = BACKUP_FILE + ".corrupted"
        os.rename(BACKUP_FILE, corrupted_name)
        print(f"Corrupted backup renamed to {corrupted_name}.")


# ---------------------------
# SCHEDULE APPOINTMENT
# ---------------------------
def schedule_appt(date, time, doctor, pid):
    """Schedule an appointment if valid."""
    if pid not in patients:
        print("Error: Patient ID not found.")
        return

    # Check for overlapping appointment for same date, time, doctor
    for appt in appointments:
        if appt[0] == date and appt[1] == time and appt[2] == doctor:
            print("Error: Time slot already taken.")
            return

    appt = (date, time, doctor, pid)
    appointments.append(appt)
    log_action(f"Scheduled {appt}")
    print("Appointment scheduled.")


# ---------------------------
# CANCEL APPOINTMENT
# ---------------------------
def cancel_appt(pid):
    """Cancel the first matching appointment for a patient ID."""
    found = None
    for appt in appointments:
        if appt[3] == pid:
            found = appt
            break

    if not found:
        print("Error: No appointment found for this patient.")
        return

    appointments.remove(found)
    log_action(f"Canceled {found}")
    print("Appointment canceled.")


# ---------------------------
# TREATMENT REPORT – GROUP BY DIAGNOSIS
# ---------------------------
def treatment_report():
    """Print patient IDs grouped by diagnosis."""
    report = {}
    for pid, data in patients.items():
        diag = data.get("diagnosis", "Unknown")
        report.setdefault(diag, []).append(pid)

    for diag, ids in report.items():
        print(f"\nDiagnosis: {diag}")
        print("Patients:", ids)


# ---------------------------
# ROLLBACK LAST 3 ACTIONS
# ---------------------------
def rollback():
    """Undo the last 3 schedule/cancel actions using the log."""
    if not os.path.exists(AUDIT_FILE):
        print("No audit log found.")
        return

    with open(AUDIT_FILE) as f:
        lines = f.readlines()

    # Remove blank or non-action lines if needed
    # At minimum keep last 3 actionable lines
    actionable = [ln for ln in lines if ("Scheduled" in ln or "Canceled" in ln)]
    if not actionable:
        print("Nothing to rollback.")
        return

    # Take last 3 actionable lines
    to_undo = actionable[-3:]

    # Undo in reverse order
    for act in reversed(to_undo):
        if "Scheduled" in act:
            # Undo schedule: remove the appointment
            try:
                appt_str = act.split("Scheduled", 1)[1].strip()
                appt = eval(appt_str)
            except Exception:
                continue
            if appt in appointments:
                appointments.remove(appt)
                print("Undo schedule:", appt)

        elif "Canceled" in act:
            # Undo cancel: re-add the appointment
            try:
                appt_str = act.split("Canceled", 1)[1].strip()
                appt = eval(appt_str)
            except Exception:
                continue
            if appt not in appointments:
                appointments.append(appt)
                print("Undo cancel:", appt)

    # Rewrite log without the undone actionable lines
    # Remove only the last occurrences of these actionable lines
    new_lines = lines[:]
    removed = 0
    for act in reversed(to_undo):
        # find last occurrence in new_lines
        for idx in range(len(new_lines) - 1, -1, -1):
            if act.strip() == new_lines[idx].strip():
                del new_lines[idx]
                removed += 1
                break
        if removed >= len(to_undo):
            break

    with open(AUDIT_FILE, "w") as f:
        f.writelines(new_lines)

    print("Rollback completed.")


# ---------------------------
# DEMO MENU
# ---------------------------
def menu():
    load_patients()

    while True:
        print("\n--- Hospital System ---")
        print("1. Schedule Appointment")
        print("2. Cancel Appointment")
        print("3. Treatment Report")
        print("4. Backup Records")
        print("5. Load Backup")
        print("6. Rollback Last 3 Actions")
        print("7. Exit")

        ch = input("Choice: ").strip()

        if ch == "1":
            date = input("Date (YYYY-MM-DD): ").strip()
            time = input("Time (HH:MM): ").strip()
            doctor = input("Doctor Name: ").strip()
            pid = input("Patient ID: ").strip()
            schedule_appt(date, time, doctor, pid)

        elif ch == "2":
            pid = input("Patient ID: ").strip()
            cancel_appt(pid)

        elif ch == "3":
            treatment_report()

        elif ch == "4":
            backup_records()

        elif ch == "5":
            load_backup()

        elif ch == "6":
            rollback()

        elif ch == "7":
            print("Goodbye!")
            break

        else:
            print("Invalid choice.")


if __name__ == "__main__":
    menu()
