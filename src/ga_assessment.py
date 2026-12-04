"""Public-safe GA definition surface; internal report evidence stays local."""
from src.master_catalog import ga_table,help_text,ROWS
CATALOG={row['Visual ID']:row for row in ROWS if row['_page'] in [0,1,3]}
def table():return ga_table()
