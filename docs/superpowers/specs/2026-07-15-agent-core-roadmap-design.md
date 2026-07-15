# mAi Agent 核心演进路线图与第一阶段设计

- 状态：待评审
- 日期：2026-07-15
- 文档类型：技术路线图 / 第一阶段设计
- 目标读者：以理解 Agent 底层机制为目标的开发者

## 1. 决策摘要

mAi 将继续采用不依赖 Agent 框架的渐进式实现方式，先建立可靠、可观察的单 Agent 工具调用闭环，再增加显式任务规划与调度。

实施顺序固定为：

1. 定义统一的 `Message`、`Action`、`Observation`、`AgentDecision`。
2. 修正完整 tool-call 消息历史。
3. 将 loop 改成有 `max_steps` 和明确终态的状态机。
4. 统一 prompt、tool schema 和 parser 的完成协议。
5. 丰富执行结果和错误回灌。
6. 打通 CLI 与完整 transcript 测试。
7. 实现 `Task`、Planner 和 Scheduler。

第一阶段选择标准库 `dataclass + Union` 表达领域模型。它比松散字典更能表达约束，又不会像引入完整校验框架那样隐藏 Agent 的基础数据流。

## 2. 背景与问题

当前代码已经包含最小工具 Agent 的主要部件：

```text
Task -> Model -> Tool Call -> Parser -> Executor -> Observation -> Model
```

但这些部件通过嵌套字典和约定字段连接，领域协议与模型供应商协议没有清晰分层。主要表现为：

- `Message` 类型声明与运行时使用的 `extra.actions` 结构不一致。
- assistant 的 tool calls 没有完整保留到下一轮模型请求。
- 普通最终回答会被 parser 当作格式错误。
- loop 依赖无限循环和异常完成正常流程，`max_steps` 尚未生效。
- prompt 模板、硬编码 system prompt 和原生 tool schema 描述了不同的输出协议。
- 执行结果不足以支持模型理解超时、标准错误和部分失败。
- CLI 只实例化 Agent，没有运行完整任务。
- 当前没有显式 `Task`、依赖关系、Planner 或 Scheduler。

这些问题的共同根因是：Agent 内部还没有稳定的领域协议和状态转换模型。

## 3. 目标

- 让 Agent 的每次思考、行动、观察和结束都能由明确类型表达。
- 隔离内部领域模型与智谱等模型供应商的消息格式。
- 让 transcript 完整、可检查、可重放。
- 让正常完成、格式错误、工具失败和资源限制具有不同语义。
- 以测试驱动方式逐步增加能力，保持每个阶段都可运行。
- 在底层单 Agent loop 稳定后，再学习显式任务规划和调度。

## 4. 非目标

- 本路线图不引入 LangChain、LangGraph、AutoGen 等 Agent 框架。
- 当前不设计多 Agent 协作、分布式调度或持久化队列。
- 当前不建设生产级权限系统、容器沙箱或远程执行平台。
- 当前不调整 API Key 的存储和加载方式。
- 第一阶段不改变 Agent 的业务能力，只统一内部语言和边界。

## 5. 设计原则

### 5.1 领域模型与供应商协议分离

Agent loop 只认识 mAi 自己的类型。智谱 SDK 的响应对象和请求字典只允许出现在 Model Adapter 内部。

### 5.2 正常流程使用返回值

模型决定继续或完成属于正常控制流，应由 `AgentDecision` 表达。异常只表示无法按预期处理的情况，例如供应商调用失败或内部不变量被破坏。

### 5.3 Transcript 是事实来源

所有 model decision、tool action 和 observation 都必须按顺序进入 transcript。下一轮模型输入由 transcript 序列化产生，而不是临时拼装一份不完整历史。

### 5.4 先闭环，后规划

Planner 生成的 Task 最终仍要交给单 Agent loop 执行。底层协议不稳定时加入 Planner，只会增加难以定位的状态和错误。

## 6. 目标架构

```text
User Task
   |
   v
Prompt Builder ---- Tool Registry
   |
   v
Transcript -> Model Adapter -> AgentDecision
   ^                              |
   |                        ToolCalls / FinalAnswer
   |                              |
   |                         Agent State Machine
   |                              |
   +----- ToolMessage <- Observation <- Executor

Later:
Planner -> Task Graph -> Scheduler -> single-task Agent loop
```

## 7. 分阶段路线图

| 阶段 | 核心问题 | 主要产物 | 完成标准 |
| --- | --- | --- | --- |
| 1. 统一领域类型 | 模块使用不同字典约定 | `Message`、`Action`、`Observation`、`AgentDecision` | 核心边界不再依赖 `dict[str, str]`；有效与无效状态有测试 |
| 2. 完整 tool-call 历史 | 第二轮请求丢失 assistant tool calls | transcript 序列化与 Model Adapter | tool call、对应 tool result 和下一轮请求形成合法序列 |
| 3. 状态机 loop | 无限循环、正常退出依赖异常 | Agent 状态、终态和 `max_steps` | 成功、步数耗尽、格式失败、模型失败有不同终态 |
| 4. 统一交互协议 | prompt、schema、parser 相互冲突 | 单一 prompt 来源和完成协议 | ToolCalls 与 FinalAnswer 都能被正常解析和处理 |
| 5. 丰富 observation | 工具失败信息不足 | 结构化执行结果与错误回灌 | stdout、stderr、exit code、timeout、cwd 可被模型观察 |
| 6. 端到端入口 | CLI 未运行 Agent，测试只覆盖局部 | 可运行 CLI、完整 transcript 测试 | CLI 能完成工具调用再正常结束；测试不依赖真实网络 |
| 7. 任务规划调度 | 只有逐步反应，没有显式任务模型 | `Task`、Planner、Scheduler | 任务可拆分、按依赖选择、记录状态并在必要时重新规划 |

阶段依赖为严格顺序。每个阶段只依赖前一阶段的稳定接口，不提前引入后续阶段的复杂度。

## 8. 第一阶段：统一领域类型

### 8.1 第一阶段要解决的问题

当前 `dict` 同时承担领域对象、供应商消息、执行结果和日志载体。字段是否存在、字段组合是否合法，只能依靠调用方记忆。

例如，assistant tool call 必须同时保留 action id、tool name 和 arguments；tool result 又必须引用同一个 action id。松散字典无法直接表达这种约束，类型声明也无法阻止错误字段组合进入 transcript。

### 8.2 方案比较

| 方案 | 优点 | 缺点 | 结论 |
| --- | --- | --- | --- |
| 继续使用 `TypedDict` | 改动小，序列化直接 | 运行时无约束，仍容易出现非法字段组合 | 不采用 |
| 标准库 `dataclass + Union` | 边界明确、易调试、无新依赖、适合学习代数数据类型 | 需要显式编写供应商转换代码 | 采用 |
| Pydantic 模型 | 校验和序列化能力强 | 增加依赖和框架行为，当前规模下会掩盖基础机制 | 暂不采用 |

### 8.3 领域类型设计

第一阶段使用可区分的数据类型表达 transcript 中可能出现的记录：

```python
@dataclass(frozen=True)
class Action:
    call_id: str
    tool_name: str
    arguments: Mapping[str, object]


@dataclass(frozen=True)
class Observation:
    call_id: str
    content: str
    is_error: bool = False
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class SystemMessage:
    content: str


@dataclass(frozen=True)
class UserMessage:
    content: str


@dataclass(frozen=True)
class ToolMessage:
    observation: Observation


@dataclass(frozen=True)
class ToolCalls:
    actions: tuple[Action, ...]
    content: str = ""


@dataclass(frozen=True)
class FinalAnswer:
    content: str


AgentDecision = ToolCalls | FinalAnswer
Message = SystemMessage | UserMessage | ToolCalls | ToolMessage | FinalAnswer
```

这里让 `ToolCalls` 和 `FinalAnswer` 同时承担两个角色：

- 它们是模型对当前状态做出的 `AgentDecision`。
- 它们也是必须写入 transcript 的 assistant message。

这样可以避免“决策对象”和“消息对象”保存两份相同 action，防止两者不一致。

### 8.4 类型不变量

- `Action.call_id`、`Action.tool_name` 必须是非空字符串。
- 一个 `ToolCalls` 至少包含一个 action。
- 同一个 `ToolCalls` 内的 `call_id` 必须唯一，并保持供应商返回顺序。
- 每个 `ToolMessage.observation.call_id` 必须引用此前 transcript 中尚未响应的 action。
- `FinalAnswer.content` 必须是非空字符串，且不能同时携带 actions。
- 工具执行失败仍然产生 `Observation`；失败不等于 transcript 中断。
- 供应商原始 response 可以进入诊断日志，但不能存入核心领域类型的必需字段。

### 8.5 模块边界

```text
Model.query(messages: Sequence[Message]) -> AgentDecision
Environment.execute(action: Action) -> Observation
Agent.step(transcript: list[Message]) -> AgentDecision
```

Model Adapter 负责两种转换：

```text
mAi Message -> provider request message
provider response -> mAi AgentDecision
```

Environment 只接收领域 `Action`，不接收供应商 tool-call 对象。Agent 只编排类型，不解析 SDK 细节。

### 8.6 第一阶段范围

包含：

- 在 `src/mai/types.py` 建立统一领域类型。
- 更新 Model 和 Environment Protocol 的方法签名。
- 为构造约束和联合类型行为增加单元测试。
- 更新 fake model 和 fake environment，使测试使用领域类型。
- 在必要位置增加临时的字典转换边界，保证迁移可分阶段进行。

不包含：

- 修正真实供应商第二轮消息序列；属于阶段 2。
- 重写 Agent loop 和终态；属于阶段 3。
- 修改 prompt 或完成协议；属于阶段 4。
- 增加完整命令执行字段；属于阶段 5。
- 实现 Planner 或 Scheduler；属于阶段 7。

### 8.7 第一阶段测试策略

测试必须脱离真实模型 API，重点验证领域规则：

1. 可以构造 system、user、tool calls、tool result 和 final answer 的完整 transcript。
2. `ToolCalls` 能表达一个或多个 action，并保持 action 顺序。
3. 空 action 列表、空 call id、重复 call id 和空 final answer 被拒绝。
4. tool observation 能通过 call id 与此前 action 对应。
5. Model 和 Environment 的 fake 实现遵循新的 Protocol。
6. 核心领域测试不导入智谱 SDK 类型。

### 8.8 第一阶段验收标准

- `Message`、`Action`、`Observation`、`AgentDecision` 各自只有一个权威定义。
- Agent、Model、Environment 的公共边界不再声明 `dict[str, str]`。
- transcript 可以完整表达一次“用户请求 -> tool call -> tool result -> final answer”。
- 非法领域状态在对象创建或 transcript 校验时被明确拒绝。
- 现有测试迁移后全部通过，并新增上述领域模型测试。
- 不发生网络调用，不改变当前 API Key 管理方式。

## 9. 后续阶段设计要点

### 9.1 阶段 2：完整 tool-call 历史

增加唯一的 transcript serializer，确保 assistant tool calls 原样转换为供应商协议；tool message 使用对应 `call_id`。通过捕获第二轮请求 payload 的测试验证消息顺序和字段完整性。

### 9.2 阶段 3：状态机 loop

定义 `READY`、`THINKING`、`ACTING`、`OBSERVING` 以及 `SUCCEEDED`、`MAX_STEPS`、`FORMAT_FAILED`、`MODEL_FAILED`、`EXECUTION_FAILED` 等终态。正常完成使用 `FinalAnswer`，异常只处理非预期故障。

### 9.3 阶段 4：统一完成协议

只保留原生 tool schema 作为 action 输出协议。没有 tool calls 且具有文本内容时解析为 `FinalAnswer`；字段缺失或 JSON 非法时才是格式错误。Prompt 模板成为 system prompt 的唯一来源。

### 9.4 阶段 5：丰富执行结果

将命令结果拆为 stdout、stderr、exit code、timeout、cwd、duration 等字段，同时生成适合模型阅读的 `content`。预期内的非零退出码和超时作为 observation 回灌。

### 9.5 阶段 6：CLI 与 transcript 测试

CLI 调用 `agent.run(task)` 并输出最终状态。端到端测试使用脚本化 fake model 覆盖至少两轮模型决策，断言完整 transcript、工具执行和最终答案。

### 9.6 阶段 7：Task、Planner 和 Scheduler

引入显式 Task 状态和依赖关系。Planner 负责拆分或重新规划；Scheduler 只选择依赖已满足的 Task；现有单任务 Agent loop 作为 Task 执行器，不复制另一套工具循环。

## 10. 风险与控制

| 风险 | 影响 | 控制方式 |
| --- | --- | --- |
| 第一阶段过度建模 | 学习重点转向类型样板代码 | 只定义闭环必需类型，不引入通用事件总线或插件系统 |
| 领域类型仍泄漏供应商字段 | 更换模型或测试时继续耦合 | `tool_name`、`call_id`、`arguments` 使用中性命名，SDK 对象止于 Adapter |
| 阶段迁移期间新旧结构并存 | 调用链难以理解 | 临时转换只放在明确边界，并在对应后续阶段删除 |
| 多 tool call 顺序或关联错误 | observation 回灌到错误 action | 保留 action 顺序，以唯一 call id 建立一对一关联并测试 |
| Planner 提前进入范围 | 单 Agent 问题被调度复杂度掩盖 | 阶段 1-6 验收完成前不实现阶段 7 |

## 11. 成功信号

- 阅读 transcript 即可解释 Agent 每一步为什么发生。
- 单元测试能够定位错误属于类型、序列化、状态机、parser 还是 executor。
- 增加第二种 Model Adapter 时无需修改 Agent loop 的领域逻辑。
- 阶段 7 的 Scheduler 能复用已验证的单任务 Agent loop。

## 12. 评审决策点

开始第一阶段实施前，需要确认以下设计选择：

1. 采用 `dataclass + Union`，不继续扩展松散字典。
2. `ToolCalls` 与 `FinalAnswer` 同时作为 decision 和 transcript message。
3. `Action` 保持工具无关，通过 `tool_name + arguments` 表达，不直接定义为 bash 命令。
4. 第一阶段只统一领域类型和边界，不提前修改阶段 2-7 的行为。

