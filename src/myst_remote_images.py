# mystmd がダウンロードした外部画像を CI の実行間で使い回すためのスクリプト
#
# mystmd は外部 URL の画像を book/_build/site/public/ に保存し、同名のファイルがあればダウンロードを省く。
# ただし public/ にはノートブックの出力画像なども入り、ビルドのたびには消されないため、
# 丸ごとキャッシュすると削除済みのファイルまでデプロイされてしまう。
# そこで、今回のビルドで実際に使われた外部画像だけを book/_build/remote-images/ に集めてキャッシュする。
#
#   python src/myst_remote_images.py restore  # ビルド前: キャッシュした画像を public/ に戻す
#   python src/myst_remote_images.py save     # ビルド後: 使われた外部画像を remote-images/ に集める
import json
import shutil
import sys
from pathlib import Path

build_dir = Path("book") / "_build"
public_dir = build_dir / "site" / "public"
content_dir = build_dir / "site" / "content"
cache_dir = build_dir / "remote-images"


def find_remote_image_files(node) -> set[str]:
    """ページの mdast から、外部 URL から取得できた画像のファイル名を集める"""
    files = set()
    if isinstance(node, dict):
        url_source = str(node.get("urlSource", ""))
        if node.get("type") == "image" and url_source.startswith(("http://", "https://")):
            name = Path(str(node.get("url", ""))).name
            # ダウンロードに失敗した画像は url が "undefined" になる
            if name and name != "undefined":
                files.add(name)
        for value in node.values():
            files |= find_remote_image_files(value)
    elif isinstance(node, list):
        for value in node:
            files |= find_remote_image_files(value)
    return files


def save() -> None:
    files = set()
    for page in content_dir.glob("*.json"):
        files |= find_remote_image_files(json.loads(page.read_text(encoding="utf-8")).get("mdast"))
    shutil.rmtree(cache_dir, ignore_errors=True)
    cache_dir.mkdir(parents=True)
    for name in sorted(files):
        if (public_dir / name).is_file():
            shutil.copy2(public_dir / name, cache_dir / name)
    print(f"saved {len(list(cache_dir.iterdir()))} remote images to {cache_dir}")


def restore() -> None:
    if not cache_dir.is_dir():
        print("no cached remote images")
        return
    public_dir.mkdir(parents=True, exist_ok=True)
    files = list(cache_dir.iterdir())
    for file in files:
        shutil.copy2(file, public_dir / file.name)
    print(f"restored {len(files)} remote images to {public_dir}")


if __name__ == "__main__":
    {"save": save, "restore": restore}[sys.argv[1]]()
