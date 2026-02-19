import pefile

def get_file_version(path: str) -> str:
    """
    Reads FileVersion from Windows PE version info.
    Returns a string like '135.0.1.0' (format depends on vendor).
    """
    pe = pefile.PE(path)
    if not hasattr(pe, "FileInfo") or not pe.FileInfo:
        raise RuntimeError(f"No version info found for: {path}")

    for fileinfo in pe.FileInfo:
        for entry in fileinfo:
            if entry.Key.decode(errors="ignore") == "StringFileInfo":
                for st in entry.StringTable:
                    kv = {k.decode(errors="ignore"): v.decode(errors="ignore") for k, v in st.entries.items()}
                    if "FileVersion" in kv:
                        return kv["FileVersion"].strip()
                    if "ProductVersion" in kv:
                        return kv["ProductVersion"].strip()

    raise RuntimeError(f"FileVersion/ProductVersion not found for: {path}")
