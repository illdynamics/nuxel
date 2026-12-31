"""Resolve literal dispatch inputs and deduplicate legacy names before matrix expansion."""
import json
import sys


def resolve(raw):
    result = []
    for key in raw.split() or ["beyond2lte", "beyond1ltexx"]:
        key = {"s10plus": "beyond2lte", "beyond1lte": "beyond1ltexx"}.get(key, key)
        if key not in {"beyond2lte", "beyond1ltexx", "g7power"}:
            raise ValueError("unsupported release target")
        if key not in result:
            result.append(key)
    return result


if __name__ == "__main__":
    print(json.dumps(resolve(sys.argv[1])))
