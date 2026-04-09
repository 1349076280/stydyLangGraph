# Python 虚拟环境完全指南 (Python Virtual Environment Guide)

## 1. 什么是虚拟环境？(The "What")
想象你有一个大厨房（你的电脑），你同时在做两道菜：
*   **A 菜**：麻婆豆腐（需要“辣椒酱 v1.0”）
*   **B 菜**：意大利面（需要“番茄酱 v2.0”）

如果没有虚拟环境，你的厨房里只能放**一瓶酱**。如果你装了辣椒酱，做意大利面就会串味；如果你装了番茄酱，麻婆豆腐就没法吃。

**虚拟环境 (Virtual Environment)** 就是给每一道菜（每一个项目）单独分配一个**“独立小厨房”**。
*   项目 A 的小厨房里放辣椒酱 v1.0。
*   项目 B 的小厨房里放番茄酱 v2.0。
*   它们互不干扰，甚至不知道对方的存在。

在 Python 中，这表现为：
*   项目 A 使用 `Django 3.0`
*   项目 B 使用 `Django 4.0`
*   **它们可以在同一台电脑上完美共存。**

---

## 2. 为什么要使用它？(The "Why")
1.  **依赖隔离**：防止不同项目之间的库版本冲突（如 `requests` 库版本打架）。
2.  **保持系统纯净**：不要把你电脑系统自带的 Python 装得乱七八糟。
3.  **方便迁移**：你可以生成一个 `requirements.txt`，别人拿到你的项目，一键就能安装出完全一样的环境。

---

## 3. 如何使用？(The "How")

### 第一步：创建虚拟环境
打开终端（Terminal / PowerShell），进入你的项目目录，运行：

```powershell
# Windows / Mac / Linux 通用
python -m venv venv
```
*   `python -m venv`：调用 Python 自带的 `venv` 模块来创建环境。
*   `venv`（第二个）：是你给这个环境起的名字，通常约定俗成就叫 `venv` 或 `.venv`。

执行完后，你会发现项目目录下多了一个 `venv` 文件夹。

### 第二步：激活虚拟环境 (最重要的步骤！)
创建后，必须**激活**它，你的命令行才会切换到这个“小厨房”里。

*   **Windows (PowerShell)**:
    ```powershell
    .\venv\Scripts\Activate.ps1
    ```
    *(如果报错“禁止运行脚本”，请先运行 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)*

*   **Windows (CMD)**:
    ```cmd
    .\venv\Scripts\activate.bat
    ```

*   **Mac / Linux**:
    ```bash
    source venv/bin/activate
    ```

**激活成功的标志**：
你的命令行前面会出现一个绿色括号，比如 `(venv) C:\Users\yz\Project>`。

### 第三步：安装依赖
激活后，你使用的 `pip` 就是这个虚拟环境独有的了。

```powershell
# 安装库
pip install requests langchain

# 导出当前环境的所有库到文件
pip freeze > requirements.txt

# 从文件批量安装库（别人拿到你项目时用这个）
pip install -r requirements.txt
```

### 第四步：退出虚拟环境
做完饭了，想回到系统大环境？

```powershell
deactivate
```

---

## 4. 常见问题 (FAQ)

**Q: `venv` 文件夹需要上传到 Git 吗？**
**A: 绝对不要！** `venv` 文件夹里包含了成千上万个文件，而且是针对你电脑系统的。请务必在 `.gitignore` 文件中添加一行：
```
venv/
```
别人只需要 `requirements.txt` 就能重新生成环境。

**Q: 每次打开终端都要激活吗？**
**A: 是的。** 每次新开一个终端窗口，默认都是系统环境。你需要重新运行激活命令。但在 VS Code / PyCharm 中，如果你选对了解释器，它通常会自动帮你激活终端。

**Q: 我之前的项目报错 ModuleNotFoundError，是不是因为没激活？**
**A: 很有可能！** 如果你把库装在虚拟环境里，但用系统 Python 去运行代码，它当然找不到库。请确保终端前有 `(venv)` 标志，或者直接使用虚拟环境里的 Python 路径（如 `.\venv\Scripts\python.exe main.py`）。
