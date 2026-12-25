import pytest
from io import StringIO
from pathlib import Path
import gzip

from .._json_api import (
    read_json,
    write_json,
    read_jsonl,
    write_jsonl,
    read_gzip_jsonl,
    write_gzip_jsonl,
)
from .._json_api import write_gzip_json, json_dumps, is_json_serializable
from .._json_api import json_loads
from ..util import force_string
from .util import make_tempdir


@pytest.mark.parametrize("sort_keys", [False, True])
def test_json_dumps_indent_none(sort_keys):
    data = {"a": [1]}
    assert json_dumps(data, indent=None, sort_keys=sort_keys) == '{"a":[1]}'


def test_json_dumps_sort_keys():
    data = {"a": 1, "c": 3, "b": 2}
    result = json_dumps(data, sort_keys=True)
    assert result == '{"a":1,"b":2,"c":3}'


def test_read_json_file():
    file_contents = '{\n    "hello": "world"\n}'
    with make_tempdir({"tmp.json": file_contents}) as temp_dir:
        file_path = temp_dir / "tmp.json"
        assert file_path.exists()
        data = read_json(file_path)
    assert len(data) == 1
    assert data["hello"] == "world"


def test_read_json_file_invalid():
    file_contents = '{\n    "hello": world\n}'
    with make_tempdir({"tmp.json": file_contents}) as temp_dir:
        file_path = temp_dir / "tmp.json"
        assert file_path.exists()
        with pytest.raises(ValueError):
            read_json(file_path)


def test_read_json_stdin(monkeypatch):
    input_data = '{\n    "hello": "world"\n}'
    monkeypatch.setattr("sys.stdin", StringIO(input_data))
    data = read_json("-")
    assert len(data) == 1
    assert data["hello"] == "world"


def test_write_json_file():
    data = {"hello": "world", "test": 123}
    # Provide two expected options, depending on how keys are ordered
    expected = [
        '{\n  "hello": "world",\n  "test": 123\n}',
        '{\n  "test": 123,\n  "hello": "world"\n}',
    ]
    with make_tempdir() as temp_dir:
        file_path = temp_dir / "tmp.json"
        write_json(file_path, data)
        with Path(file_path).open("r", encoding="utf8") as f:
            assert f.read() in expected


def test_write_json_file_gzip():
    data = {"hello": "world", "test": 123}
    # Provide two expected options, depending on how keys are ordered
    expected = [
        '{\n  "hello": "world",\n  "test": 123\n}',
        '{\n  "test": 123,\n  "hello": "world"\n}',
    ]
    with make_tempdir() as temp_dir:
        file_path = force_string(temp_dir / "tmp.json")
        write_gzip_json(file_path, data)
        with gzip.open(file_path, "r") as f:
            assert f.read().decode("utf8") in expected


def test_write_json_stdout(capsys):
    data = {"hello": "world", "test": 123}
    # Provide two expected options, depending on how keys are ordered
    expected = [
        '{\n  "hello": "world",\n  "test": 123\n}\n',
        '{\n  "test": 123,\n  "hello": "world"\n}\n',
    ]
    write_json("-", data)
    captured = capsys.readouterr()
    assert captured.out in expected


def test_read_jsonl_file():
    file_contents = '{"hello": "world"}\n{"test": 123}'
    with make_tempdir({"tmp.json": file_contents}) as temp_dir:
        file_path = temp_dir / "tmp.json"
        assert file_path.exists()
        data = read_jsonl(file_path)
        # Make sure this returns a generator, not just a list
        assert not hasattr(data, "__len__")
        data = list(data)
    assert len(data) == 2
    assert len(data[0]) == 1
    assert len(data[1]) == 1
    assert data[0]["hello"] == "world"
    assert data[1]["test"] == 123


def test_read_jsonl_file_invalid():
    file_contents = '{"hello": world}\n{"test": 123}'
    with make_tempdir({"tmp.json": file_contents}) as temp_dir:
        file_path = temp_dir / "tmp.json"
        assert file_path.exists()
        with pytest.raises(ValueError):
            data = list(read_jsonl(file_path))
        data = list(read_jsonl(file_path, skip=True))
    assert len(data) == 1
    assert len(data[0]) == 1
    assert data[0]["test"] == 123


def test_read_jsonl_stdin(monkeypatch):
    input_data = '{"hello": "world"}\n{"test": 123}'
    monkeypatch.setattr("sys.stdin", StringIO(input_data))
    data = read_jsonl("-")
    # Make sure this returns a generator, not just a list
    assert not hasattr(data, "__len__")
    data = list(data)
    assert len(data) == 2
    assert len(data[0]) == 1
    assert len(data[1]) == 1
    assert data[0]["hello"] == "world"
    assert data[1]["test"] == 123


def test_write_jsonl_file():
    data = [{"hello": "world"}, {"test": 123}]
    with make_tempdir() as temp_dir:
        file_path = temp_dir / "tmp.json"
        write_jsonl(file_path, data)
        with Path(file_path).open("r", encoding="utf8") as f:
            assert f.read() == '{"hello":"world"}\n{"test":123}\n'


def test_write_jsonl_file_append():
    data = [{"hello": "world"}, {"test": 123}]
    expected = '{"hello":"world"}\n{"test":123}\n\n{"hello":"world"}\n{"test":123}\n'
    with make_tempdir() as temp_dir:
        file_path = temp_dir / "tmp.json"
        write_jsonl(file_path, data)
        write_jsonl(file_path, data, append=True)
        with Path(file_path).open("r", encoding="utf8") as f:
            assert f.read() == expected


def test_write_jsonl_file_append_no_new_line():
    data = [{"hello": "world"}, {"test": 123}]
    expected = '{"hello":"world"}\n{"test":123}\n{"hello":"world"}\n{"test":123}\n'
    with make_tempdir() as temp_dir:
        file_path = temp_dir / "tmp.json"
        write_jsonl(file_path, data)
        write_jsonl(file_path, data, append=True, append_new_line=False)
        with Path(file_path).open("r", encoding="utf8") as f:
            assert f.read() == expected


def test_write_jsonl_stdout(capsys):
    data = [{"hello": "world"}, {"test": 123}]
    write_jsonl("-", data)
    captured = capsys.readouterr()
    assert captured.out == '{"hello":"world"}\n{"test":123}\n'


@pytest.mark.parametrize(
    "obj,expected",
    [
        (["a", "b", 1, 2], True),
        ({"a": "b", "c": 123}, True),
        ("hello", True),
        (lambda x: x, False),
    ],
)
def test_is_json_serializable(obj, expected):
    assert is_json_serializable(obj) == expected


@pytest.mark.parametrize(
    "obj,expected",
    [
        ("-32", -32),
        ("32", 32),
        ("0", 0),
        ("-0", 0),
    ],
)
def test_json_loads_number_string(obj, expected):
    assert json_loads(obj) == expected


@pytest.mark.parametrize(
    "obj",
    ["HI", "-", "-?", "?!", "THIS IS A STRING"],
)
def test_json_loads_raises(obj):
    with pytest.raises(ValueError):
        json_loads(obj)


def test_unsupported_type_error():
    with pytest.raises(TypeError, match="is not JSON serializable"):
        s = json_dumps({1, 2})


def test_unsupported_type_error_numpy():
    numpy = pytest.importorskip("numpy")
    f = numpy.float32()
    with pytest.raises(TypeError, match="is not JSON serializable"):
        s = json_dumps(f)


def test_write_jsonl_gzip():
    """Tests writing data to a gzipped .jsonl file."""
    data = [{"hello": "world"}, {"test": 123}]
    expected = ['{"hello":"world"}\n', '{"test":123}\n']

    with make_tempdir() as temp_dir:
        file_path = temp_dir / "tmp.json"
        write_gzip_jsonl(file_path, data)
        with gzip.open(file_path, "r") as f:
            assert [line.decode("utf8") for line in f.readlines()] == expected


def test_write_jsonl_gzip_consumes_iterator_incrementally(tmp_path, monkeypatch):
    written = []
    original_write = gzip.GzipFile.write

    def record_write(stream, data):
        written.append(data)
        return original_write(stream, data)

    monkeypatch.setattr(gzip.GzipFile, "write", record_write)

    def rows():
        yield {"id": 1}
        assert written == [b'{"id":1}\n']
        yield {"id": 2}

    file_path = tmp_path / "records.jsonl.gz"
    write_gzip_jsonl(file_path, rows())
    assert list(read_gzip_jsonl(file_path)) == [{"id": 1}, {"id": 2}]


def test_write_jsonl_gzip_append():
    """Tests appending data to a gzipped .jsonl file."""
    data = [{"hello": "world"}, {"test": 123}]
    expected = [
        '{"hello":"world"}\n',
        '{"test":123}\n',
        "\n",
        '{"hello":"world"}\n',
        '{"test":123}\n',
    ]
    with make_tempdir() as temp_dir:
        file_path = temp_dir / "tmp.json"
        write_gzip_jsonl(file_path, data)
        write_gzip_jsonl(file_path, data, append=True)
        with gzip.open(file_path, "r") as f:
            assert [line.decode("utf8") for line in f.readlines()] == expected
        assert list(read_gzip_jsonl(file_path)) == data + data


def test_read_jsonl_gzip():
    """Tests reading data from a gzipped .jsonl file."""
    file_contents = [{"hello": "world"}, {"test": 123}]
    with make_tempdir() as temp_dir:
        file_path = temp_dir / "tmp.json"
        with gzip.open(file_path, "w") as f:
            f.writelines(
                [(json_dumps(line) + "\n").encode("utf-8") for line in file_contents]
            )
        assert file_path.exists()
        data = read_gzip_jsonl(file_path)
        # Make sure this returns a generator, not just a list
        assert not hasattr(data, "__len__")
        data = list(data)
    assert len(data) == 2
    assert len(data[0]) == 1
    assert len(data[1]) == 1
    assert data[0]["hello"] == "world"
    assert data[1]["test"] == 123


@pytest.mark.parametrize("blank_line", ["\n", " \t\r\n"])
@pytest.mark.parametrize("skip", [False, True])
def test_read_jsonl_gzip_blank_lines(tmp_path, blank_line, skip):
    file_path = tmp_path / "data.jsonl.gz"
    contents = blank_line + '{"text":"café"}\n' + blank_line + '{"id":2}\n' + blank_line
    with gzip.open(file_path, "wb") as f:
        f.write(contents.encode("utf8"))
    assert list(read_gzip_jsonl(file_path, skip=skip)) == [{"text": "café"}, {"id": 2}]


@pytest.mark.parametrize("skip", [False, True])
def test_read_jsonl_gzip_invalid_line(tmp_path, skip):
    file_path = tmp_path / "data.jsonl.gz"
    with gzip.open(file_path, "wb") as f:
        f.write(b'{"id":1}\ninvalid\n{"id":2}\n')
    if skip:
        assert list(read_gzip_jsonl(file_path, skip=True)) == [{"id": 1}, {"id": 2}]
    else:
        with pytest.raises(ValueError, match="invalid"):
            list(read_gzip_jsonl(file_path))


def test_read_jsonl_gzip_invalid_line_message(tmp_path):
    # Line numbers count blank lines, and bytes lines are shown decoded
    file_path = tmp_path / "data.jsonl.gz"
    with gzip.open(file_path, "wb") as f:
        f.write('{"id":1}\n\n{"id":2}\ninvalid café\n'.encode("utf8"))
    with pytest.raises(ValueError) as excinfo:
        list(read_gzip_jsonl(file_path))
    assert str(excinfo.value) == "Invalid JSON on line 4: invalid café"


def test_read_jsonl_invalid_line_number_after_skipped_line(tmp_path):
    # A line skipped as invalid still counts towards later line numbers
    file_path = tmp_path / "data.jsonl"
    file_path.write_text('{"id":1}\n\nbad\n{"id":2}\n', encoding="utf8")
    assert list(read_jsonl(file_path, skip=True)) == [{"id": 1}, {"id": 2}]
    file_path.write_text('{"id":1}\n\n{"id":2}\nbad\n', encoding="utf8")
    with pytest.raises(ValueError, match="^Invalid JSON on line 4: bad$"):
        list(read_jsonl(file_path))


def test_read_jsonl_gzip_falsy_values(tmp_path):
    file_path = tmp_path / "data.jsonl.gz"
    with gzip.open(file_path, "wb") as f:
        f.write(b'0\nfalse\nnull\n""\n{}\n[]\n')
    assert list(read_gzip_jsonl(file_path)) == [0, False, None, "", {}, []]
