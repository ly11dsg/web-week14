# 个人留言板网站

song junwei 的网页编程作业，包含首页、个人介绍和留言板。

[GitHub Pages](https://ly11dsg.github.io/web-week14/) · [源码仓库](https://github.com/ly11dsg/web-week14)

## 怎么运行

打开 GitHub Pages 就能用，留言保存在当前浏览器。也可以在 VS Code 终端运行 `python server.py`，再打开 [localhost:8000](http://localhost:8000/)。

## 功能和代码

- 首页可以换问候语、切换深色模式和点击计数，交互写在 `site.js`。
- 窄屏放不下三项导航，就用 `style.css` 把链接收进「菜单」。
- 留言可以发布、按编号查询、修改和删除，刷新后还能找到原留言。`guestbook.js` 负责表单和列表，`server.py` 提供留言接口。

## 截图

![深色模式与点击次数](01-dark-counter.jpg)

![发布留言与编号](02-new-message.jpg)

![修改同一条留言后的列表](03-edited-message.jpg)
