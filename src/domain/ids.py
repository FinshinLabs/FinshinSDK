"""标识值类型

- 定义跨 DTO 共用的字符串段语义类型
- NewType 运行时即原 str，仅静态检查区分段义
"""

from typing import NewType

# 联合键
SessionKey = NewType("SessionKey", str)
MessageKey = NewType("MessageKey", str)
PrincipalKey = NewType("PrincipalKey", str)
TaskKey = NewType("TaskKey", str)

# 平台原始标识
ChatId = NewType("ChatId", str)
UserId = NewType("UserId", str)
MessageId = NewType("MessageId", str)

# 派生单段码
ContainerCode = NewType("ContainerCode", str)
PlatformCode = NewType("PlatformCode", str)
SourceCode = NewType("SourceCode", str)
ProfileKey = NewType("ProfileKey", str)
