"""Adapter uniquement des lignes produites par make_sample_excel."""
from pathlib import Path
from subprocess import run
import sys
import tempfile
import openpyxl

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "demo.xlsx"
    run([sys.executable, "manage.py", "make_sample_excel", str(path), "--days", "15"], check=True)
    book = openpyxl.load_workbook(path)
    for index, row in enumerate(book.active.iter_rows(min_row=2)):
        day, slot = divmod(index, 12)
        if row[4].value == "Dr Demo 01":
            row[3].value = "Cardiologie"
        elif row[3].value == "Radiologie":
            row[3].value = "Généraliste"
        # Conserver six spécialités et une seule file de cardiologie.
        booked = slot < (4 if day < 141 else 3)
        row[5].value = f"Patient fictif {slot+1}" if booked else None
        row[7].value = "web" if booked else None
        row[8].value = "Booked" if booked else "Available"
    book.save(sys.argv[1])
