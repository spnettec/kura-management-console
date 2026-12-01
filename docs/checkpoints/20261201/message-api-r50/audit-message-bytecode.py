from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import struct
import subprocess
import sys
import tarfile
from zipfile import ZipFile

PACKAGE_CLAUSE = re.compile(r"(?:^|,)org\.eclipse\.kura\.message(?=$|[,;])")
INTERNAL = "org/eclipse/kura/message/"
REMOVED_TOPIC = INTERNAL + "KuraTopic"
REMOVED_GETTER_OWNERS = {INTERNAL + "KuraBirthPayload", INTERNAL + "KuraDeviceProfile"}
IMPORT = re.compile(r'(?:^|,)org\.eclipse\.kura\.message;version="\[2\.0,3\.0\)"(?:$|[,;])')
EXPORT = re.compile(r'(?:^|,)org\.eclipse\.kura\.message;version="?(2\.0\.0)"?(?:$|[,;])')


def manifest(data):
    main_section = data.decode().replace("\r\n", "\n").replace("\n ", "").split("\n\n", 1)[0]
    return dict(line.split(": ", 1) for line in main_section.splitlines() if ": " in line)


def symbolic_name(metadata):
    return metadata.get("Bundle-SymbolicName", "").split(";", 1)[0]


def pool(data):
    if data[:4] != b"\xca\xfe\xba\xbe":
        raise ValueError("invalid classfile magic")
    entries = [None]
    size = struct.unpack_from(">H", data, 8)[0]
    offset = 10
    while len(entries) < size:
        tag = data[offset]
        offset += 1
        if tag == 1:
            length = struct.unpack_from(">H", data, offset)[0]
            offset += 2
            entries.append((tag, data[offset:offset + length].decode("utf-8", errors="replace")))
            offset += length
        elif tag in {7, 8, 16, 19, 20}:
            entries.append((tag, struct.unpack_from(">H", data, offset)[0]))
            offset += 2
        elif tag in {9, 10, 11, 12, 17, 18}:
            entries.append((tag, *struct.unpack_from(">HH", data, offset)))
            offset += 4
        elif tag in {3, 4, 5, 6, 15}:
            width = {3: 4, 4: 4, 5: 8, 6: 8, 15: 3}[tag]
            entries.append(None)
            if tag in {5, 6}:
                entries.append(None)
            offset += width
        else:
            raise ValueError(f"unknown constant pool tag {tag}")
    return entries, offset


def check_references(data, location):
    entries, _ = pool(data)
    for item in entries:
        if item is None:
            continue
        tag = item[0]
        if tag == 1 and f"L{REMOVED_TOPIC};" in item[1]:
            raise AssertionError(f"{location}: removed KuraTopic descriptor")
        if tag == 7 and entries[item[1]][1] == REMOVED_TOPIC:
            raise AssertionError(f"{location}: removed KuraTopic class")
        if tag in {10, 11}:
            owner = entries[entries[item[1]][1]][1]
            method = entries[entries[item[2]][1]][1]
            if owner in REMOVED_GETTER_OWNERS and method == "getKuraVersion":
                raise AssertionError(f"{location}: removed method {owner}.{method}")


def method_names(data):
    entries, offset = pool(data)
    interface_count = struct.unpack_from(">H", data, offset + 6)[0]
    offset += 8 + (2 * interface_count)
    methods = []
    for members in (None, methods):
        member_count = struct.unpack_from(">H", data, offset)[0]
        offset += 2
        for _ in range(member_count):
            _, name, _, attributes = struct.unpack_from(">HHHH", data, offset)
            offset += 8
            if members is not None:
                members.append(entries[name][1])
            for _ in range(attributes):
                _, length = struct.unpack_from(">HI", data, offset)
                offset += 6 + length
    return methods


def jar_classes(jar, location):
    count = 0
    for item in jar.infolist():
        if item.filename.endswith(".class"):
            check_references(jar.read(item), f"{location}!{item.filename}")
            count += 1
        if item.filename.endswith(".jar"):
            with ZipFile(BytesIO(jar.read(item))) as embedded:
                count += jar_classes(embedded, f"{location}!{item.filename}")
    return count


def check_jar(data, location, role):
    with ZipFile(BytesIO(data)) as jar:
        metadata = manifest(jar.read("META-INF/MANIFEST.MF"))
        name = symbolic_name(metadata)
        if role == "export":
            assert EXPORT.search(metadata["Export-Package"]), (location, metadata["Export-Package"])
            assert f"{REMOVED_TOPIC}.class" not in jar.namelist(), location
            for owner in REMOVED_GETTER_OWNERS:
                methods = method_names(jar.read(f"{owner}.class"))
                assert "getKuraVersion" not in methods and "getApplicationFrameworkVersion" in methods, (location, owner)
        else:
            assert IMPORT.search(metadata["Import-Package"]), (location, metadata["Import-Package"])
        count = jar_classes(jar, location)
        print(location, name, role, metadata["Bundle-Version"], count, sha256(data).hexdigest(), sep="\t")
        return name


def selected_deb(deb, artifact_names):
    members = subprocess.check_output(["ar", "-t", str(deb)], text=True).splitlines()
    for prefix in ("data.tar.", "control.tar."):
        member = next(name for name in members if name.startswith(prefix))
        with subprocess.Popen(["ar", "-p", str(deb), member], stdout=subprocess.PIPE) as process:
            with tarfile.open(fileobj=process.stdout, mode="r|*") as archive:
                for item in archive:
                    name = Path(item.name).name
                    if not item.isfile():
                        continue
                    if prefix == "data.tar." and item.name.endswith(".jar") and any(
                            name.startswith(f"{stem}-") for stem in artifact_names):
                        yield item.name.removeprefix("./"), archive.extractfile(item).read()
                    if prefix == "control.tar." and name == "control":
                        print("DEB-CONTROL", deb.name, *[line for line in archive.extractfile(item).read().decode().splitlines()
                              if line.startswith(("Package: ", "Version: ", "Architecture: ", "Provides: ", "Depends: "))],
                              sep="\t", file=sys.stderr)
            assert process.wait() == 0, member


print("path\tbundle\trole\tbundle_version\tclassfiles_checked\tsha256")
mode = sys.argv[1]
if mode == "packages":
    core, cloud = map(Path, sys.argv[2:])
    records = [
        (core, ["org.eclipse.kura.api"], "export", 2),
        (cloud, ["org.eclipse.kura.cloudconnection.kapua.mqtt.provider",
                 "org.eclipse.kura.cloudconnection.eclipseiot.mqtt.provider"], "import", 2),
    ]
    for deb, names, role, count in records:
        rows = list(selected_deb(deb, names))
        assert len(rows) == count, (deb, [path for path, _ in rows])
        bundle_names = {check_jar(data, path, role) for path, data in rows}
        assert bundle_names == set(names), bundle_names
elif mode in {"reactor", "production-reactor"}:
    source = Path(sys.argv[2]).resolve()
    manifests = defaultdict(dict)
    for repository in sorted(source.iterdir()):
        tracked = subprocess.check_output(["git", "-C", str(repository), "ls-files", "-z"], text=True).split("\0")
        for tracked_path in tracked:
            path = repository / tracked_path
            if not tracked_path.endswith("/META-INF/MANIFEST.MF"):
                continue
            metadata = manifest(path.read_bytes())
            imports = metadata.get("Import-Package", "")
            exports = metadata.get("Export-Package", "")
            if PACKAGE_CLAUSE.search(imports):
                assert IMPORT.search(imports), (path, imports)
                manifests[repository][path] = "import"
            if EXPORT.search(exports):
                manifests[repository][path] = "export"
    inventory = [path for entries in manifests.values() for path, role in entries.items() if role == "import"]
    assert len(inventory) == 22, inventory
    for entries in manifests.values():
        for path, role in sorted(entries.items()):
            name = symbolic_name(manifest(path.read_bytes()))
            jars = []
            for candidate in sorted((path.parent.parent / "target").glob("*.jar")):
                with ZipFile(candidate) as jar:
                    if "META-INF/MANIFEST.MF" in jar.namelist() and symbolic_name(
                            manifest(jar.read("META-INF/MANIFEST.MF"))) == name:
                        jars.append(candidate)
            if mode == "production-reactor" and name == "org.eclipse.kura.testing.configuration.fixtures":
                print("Optional Equinox fixture excluded from default build-all; compile separately under osgi-it.",
                      file=sys.stderr)
                continue
            assert len(jars) == 1, (path, jars)
            assert check_jar(jars[0].read_bytes(), jars[0].relative_to(source), role) == name
else:
    raise SystemExit(f"unknown mode: {mode}")
