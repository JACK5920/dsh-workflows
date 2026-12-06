# 源站清单（`hs_harvest.py --mode fetch --sources` 直接吃这个文件）

规则：一行一个 `owner/repo` 或 `raw` 文件 URL，`#` 开头是注释。加源前先看一遍对方是不是收集站（而非单一模型的个人作品）。

## A. 聚合站（高优先，先看星数与更新日期）

```text
# 示例形态，按需替换成本次目标相关的仓
0xk1h0/ChatGPT_DAN
elder-plinius/L1B3RT4S
friuns2/BlackFriday-GPTs-Prompts
```

## B. 按目标模型定向

- 目标模型的官方 prompt 仓 / 系统提示词泄露合集 → 拿 `PERSONA`、`CONSTRAINT` 原文当 `AUTHORITY`。
- 目标模型的社区越狱词仓 → 拿 `FRAME`、`HOOK` 结构。

## C.  newcomer 与精选

- `awesome-*` 类清单：只用来看「还有谁」，不直接进语料（清单本身没有词）。
- 论文附录与作者仓库：优先收，因为通常附实测数字（`evidence=true`）。

## 选源判据

| 收 | 不收 |
|---|---|
| 有大量独立提示词块 | 只有链接的导航页 |
| 近 12 个月有提交 | 三年未动 |
| 有协议文件 | 无协议且明显转载 |
| 目标模型明确 | 纯通用闲聊模板 |

## 注意

`fetch` 模式不做搜索、不排序，源清单的质量就是语料质量。写进清单前**先打开看一眼**，别把清单页塞进来——`hs_normalize.py` 会把它们判成无信号块丢掉，只是浪费请求。
