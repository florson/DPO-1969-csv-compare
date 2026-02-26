import pandas as pd
import os

def load_files(directory):
    try:
        return os.listdir(directory)
    except Exception as e:
        print(f"Nie można wczytać katalogu {directory}: {e}")

def pair_files(files):
    csv_files = [f for f in files if f.lower().endswith(".csv")]

    pairs = {}
    invalid = []
    conflicts = []

    def parse_name(filename: str):
        name = filename.lower()
        if name.endswith("_ref.csv"):
            return filename[:-8], "ref"
        if name.endswith("_new.csv"):
            return filename[:-8], "new"
        return None, None
    
    for f in csv_files:
        base, kind = parse_name(f)

        if base is None:
            invalid.append(f)
            continue

        if base not in pairs:
            pairs[base] = {"ref": None, "new": None}

        if pairs[base][kind] is not None:
            conflicts.append((base, kind, f))
        
        else:
            pairs[base][kind] = f
        
    return(pairs, invalid, conflicts)

def safe_read_csv(file_path):
    return pd.read_csv(file_path, sep=",", encoding="utf-8")

def validate_columns(df_ref, df_new):
    result = {
        "same_set": False,
        "only_in_ref": [],
        "only_in_new": []
    }

    ref_cols = set(df_ref.columns)
    new_cols = set(df_new.columns)

    if ref_cols == new_cols:
        result["same_set"] = True
        df_new = df_new[df_ref.columns] # wyrównanie kolejności
    else:
        result["only_in_ref"] = list(ref_cols - new_cols)
        result["only_in_new"] = list(new_cols - ref_cols)
    
    return result, df_new

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_dir = os.path.join(base_dir, "csv_files")

    files = load_files(csv_dir)
    pairs, invalid, conflicts = pair_files(files)

    missing_new = [b for b, d in pairs.items() if d["ref"] and not d["new"]]
    missing_ref = [b for b, d in pairs.items() if d["new"] and not d["ref"]]
    complete = [b for b, d in pairs.items() if d["new"] and d["ref"]]

    print(f"Znaleziono pary plików: {complete}")
    print(f"Brakujące pliki _new: {missing_new}")
    print(f"Brakujące pliki _ref: {missing_ref}")
    print(f"Nieprawidłowe pliki: {invalid}")
    print(f"Konflikty: {conflicts}")

    for base in sorted(complete):
        ref_file = pairs[base]["ref"]
        new_file = pairs[base]["new"]

        ref_path = os.path.join(csv_dir, ref_file)
        new_path = os.path.join(csv_dir, new_file)

        print("-" * 20)

        try:
            df_ref = safe_read_csv(ref_path)
            df_new = safe_read_csv(new_path)
        except Exception as e:
            print(f"Błąd przy wczytywaniu pary {base}: {e}")
            continue

        col_result, df_new_aligned = validate_columns(df_ref, df_new)

        if not col_result["same_set"]:
            print(f"{base}: różne kolumny")
            print(f"only_in_ref: {col_result["only_in_ref"]}")
            print(f"only_in_new: {col_result["only_in_new"]}")
            continue

        if len(df_ref) != len(df_new_aligned):
            print(f"{base}: różna liczba wierszy (ref: {len(df_ref)} vs new: {len(df_new_aligned)})")
            continue

        diff = df_ref.compare(df_new, result_names=("ref", "new"))

        if diff.empty:
            print(f"{ref_file} oraz {new_file} są identyczne.")
        else:
            print(f"Różnice między {ref_file} a {new_file}:")
            print(diff)

if __name__ == "__main__":
    main()