# 朱海平的个人博客（zhuhaiping）

基于 **Hexo 8.1.2** + **Matery** 主题搭建的个人博客，部署于 GitHub Pages。

## 环境要求
- Git
- Node.js 22+（本项目使用 Node v22.23.4 构建验证）
- npm

## 常用命令

在 `zhuhaiping` 目录下打开 Git Bash 执行：

```bash
npx hexo clean      # 清理缓存与静态文件
npx hexo generate   # 生成静态网站（public 目录）
npx hexo server     # 本地预览 http://localhost:4000
npx hexo deploy     # 部署到 GitHub Pages（一键三命令：npx hexo clean && npx hexo g && npx hexo deploy）
```

## 目录说明
- `source/_posts/`：博客 Markdown 源文章
  - 奇迹·笨小孩观影记录
  - 乐业中国·第二季观影记录（大学生创业励志观后感）
  - 上海餐饮_清洗后数据分析（含 ECharts 图表与 xlsx 下载）
- `source/files/`：上海餐饮清洗后 xlsx 与统计汇总 CSV 附件
- `themes/matery/`：Matery 主题
- `public/`：Hexo 生成的静态部署文件（部署时自动推送到 GitHub 仓库）

> 课程打包提交时，按课程要求删除 `node_modules` 后再压缩整个文件夹即可。
