# AI Dev Workspace

单人本地开发工作台。打开示例项目「灵感书签」即可查看七个阶段及配套工具，点击阶段可维护任务、技术栈、AI 协作、Bug 和文档链接。示例记录用于演示。

![七阶段总览](docs/01-overview.png)

## 本地运行

macOS 在安装 Python 3.10+、Node.js 22+ 和 npm 后，双击「启动工作台.command」，待终端显示服务已启动，在浏览器打开 http://127.0.0.1:8765 。首次需要联网安装依赖。按 Ctrl+C 关闭服务。修改前端后运行 npm run build 并重启。

其他平台可在项目目录创建并激活 Python 虚拟环境，再依次执行：

~~~sh
pip install -r requirements.txt
npm ci
npm run build
python -m uvicorn server:app --host 127.0.0.1 --port 8765
~~~

SQLite 数据保存在 data/workspace.db。首次运行会生成示例项目。关闭程序后可复制数据库备份。个人项目数据不随仓库分发。

## 演示

[观看或下载实际操作录屏](docs/demo.webm) · [查看制作说明](docs/题目一.md)

演示从首页进入功能开发，手动记录 AI 建议和人工调整，刷新页面检查保存结果，再预览并下载项目上下文。技术栈为 Vue 3、Element Plus、Vite、FastAPI、SQLAlchemy 和 SQLite。
