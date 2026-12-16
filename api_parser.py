"""接口文档解析模块：读取 OpenAPI 规范，提取结构化的接口清单。

不做成通用 OpenAPI 解析器（那是轮子），只提取生成脚本真正需要的信息：
方法、路径、操作ID、参数（含位置与校验规则）、请求体字段与约束。
"""
import json


def load_spec(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _parse_schema(schema: dict) -> list[dict]:
    """解析对象 schema 的字段，提取名称、类型、必填、约束。"""
    fields = []
    required = set(schema.get("required", []))
    for name, prop in schema.get("properties", {}).items():
        fields.append({
            "name": name,
            "type": prop.get("type", "string"),
            "required": name in required,
            "minLength": prop.get("minLength"),
            "maxLength": prop.get("maxLength"),
            "pattern": prop.get("pattern"),
            "description": prop.get("description", ""),
        })
    return fields


def extract_endpoints(spec: dict) -> list[dict]:
    """把 OpenAPI 的 paths 转成扁平的接口列表。"""
    endpoints = []
    base_url = ""
    if spec.get("servers"):
        base_url = spec["servers"][0].get("url", "")

    for path, methods in spec.get("paths", {}).items():
        for method, detail in methods.items():
            if method.lower() not in ("get", "post", "put", "delete", "patch"):
                continue
            ep = {
                "method": method.upper(),
                "path": path,
                "summary": detail.get("summary", ""),
                "operationId": detail.get("operationId", ""),
                "base_url": base_url,
                "params": [],
                "body_fields": [],
            }
            # 路径 / 查询参数
            for p in detail.get("parameters", []):
                ep["params"].append({
                    "name": p.get("name"),
                    "in": p.get("in"),
                    "required": p.get("required", False),
                    "type": p.get("schema", {}).get("type", "string"),
                })
            # 请求体字段
            body = detail.get("requestBody", {})
            content = body.get("content", {})
            json_schema = content.get("application/json", {}).get("schema", {})
            if json_schema:
                ep["body_fields"] = _parse_schema(json_schema)
            endpoints.append(ep)
    return endpoints


if __name__ == "__main__":
    spec = load_spec("sample/openapi.json")
    for ep in extract_endpoints(spec):
        print(f"{ep['method']:6} {ep['path']:20} {ep['summary']}")
        for f in ep["body_fields"]:
            print(f"        字段 {f['name']}({f['type']}) 必填={f['required']} "
                  f"长度={f['minLength']}~{f['maxLength']}")
