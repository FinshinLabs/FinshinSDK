"""主人占位填充

- 主人为空时保留占位符
"""

OWNER_PLACEHOLDER = "{OWNER_ID}"


def inject_owner(text: str, owner_id: str) -> str:
    """把主人 id 填进占位符，主人为空即原样交出"""
    return text.replace(OWNER_PLACEHOLDER, owner_id) if owner_id.strip() else text
