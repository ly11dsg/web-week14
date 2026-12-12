# 个人留言板网站

这是 song junwei 的网页编程期末项目。网站有首页、个人介绍和留言板三个中文页面。

- [GitHub 仓库](https://github.com/ly11dsg/web-week14)
- [GitHub Pages 网站](https://ly11dsg.github.io/web-week14/)

## 运行方法

打开 GitHub Pages 的留言板就可以发布、查询、修改和删除留言。刷新后仍能看到自己写的内容。公开网页使用浏览器的 `localStorage`，每个浏览器保存自己的留言。浏览器清除网站数据后，公开版的留言也会清除。[打开公开留言板](https://ly11dsg.github.io/web-week14/guestbook.html)

按课程要求录制 `localhost` 部分时，在 VS Code 中打开 `web-week14` 文件夹。点开「终端 → 新建终端」，运行 `python --version`，确认电脑有 Python 3.8 或以上，再执行：

```powershell
python server.py
```

终端打印网址后，在 Chrome 打开 [http://localhost:8000/](http://localhost:8000/)。需要保留终端窗口，结束时按 `Ctrl+C`。Windows 上也可以用 `py -3 server.py`。如果 8000 端口已被占用，运行 `python server.py --port 8001`，并在浏览器里打开 `http://localhost:8001/`。

本机留言服务只监听本机，使用 Python 标准库，无需额外安装依赖。

- **课程接口**。从课程公告附件解压 `config.json`，放在 `guestbook.html` 旁边。保留原有的 `API_BASE_URL` 和 `API_PUBLIC_KEY`，只把 `BOOK_ID` 改成 `song-junwei`。重新启动后，终端显示「课程接口模式」。真实配置和密钥只留在本机。
- **本机练习**。没有课程配置时，运行同样的命令会进入本机留言模式。运行目录里的 `messages-song-junwei.json` 会在首次发布后建立，保留留言和下一个编号。报告截图来自这个模式。课程接口的请求格式按第 13 周示例实现，实际连通性需要用课堂发放的公开密钥确认。[第 13 周留言板示例](https://github.com/gbox3d/teaching_repo/tree/main/web_programming/weeks/week13_guestbook_crud/examples/day2/web-week13)

## 主要功能

- 首页可以更换问候语、切换浅色和深色模式，并点击累计次数。主题和次数会保存在当前浏览器。
- 宽屏直接显示导航，375 像素下通过「菜单」展开和收起三个页面的链接。
- 留言板默认填写 `song junwei`，发布后显示留言编号。可以刷新查看原留言，也可以按编号查询。当前浏览器只可以修改和删除自己发布的留言，删除后按原编号查询会显示 `[]`。

## 代码说明和解决的问题

- `index.html`、`about.html` 和 `guestbook.html` 是三个页面，`style.css` 处理基本布局、窄屏菜单和深色配色。
- `site.js` 负责菜单、主题、问候语和计数。页面切换后会读取之前保存的主题设置。
- `guestbook.js` 在公开版直接读写浏览器存储，在 `localhost` 上调用 `server.py` 提供的留言接口。每次发布会分配一个新编号，删除后按原编号查询可以看到空结果。
- 页面用 `textContent` 显示留言文本，避免把留言里输入的尖括号当作 HTML 标签。服务端也会检查请求是否来自发布时的浏览器，避免误改其他人的留言。

## 验收截图

1. 深色模式和点击次数

   ![深色模式和点击次数](01-dark-counter.jpg)

2. 发布留言后显示编号和正文

   ![发布留言后显示编号](02-new-message.jpg)

3. 修改同一条留言后显示的新正文

   ![修改后的留言列表](03-edited-message.jpg)
