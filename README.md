<p align="center">
  <a href="#简体中文">简体中文</a> |
  <a href="#繁體中文">繁體中文</a> |
  <a href="#english">English</a>
</p>

---

<h1 id="简体中文">简体中文</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Flask-Web_Framework-red.svg" alt="Flask" />
  <img src="https://img.shields.io/badge/SQLite-FTS5-orange.svg" alt="SQLite FTS5" />
</p>

<p align="center">
  <strong>ReadVault</strong> — 轻量级自托管稍后阅读引擎<br/>
  <sub>零外部依赖 · 纯Python标准库 · 一键部署</sub>
</p>

<p align="center">
  <img src="https://via.placeholder.com/800x450?text=ReadVault+Screenshot" alt="ReadVault 截图" width="800" />
</p>

---

## 目录

- [项目简介](#项目简介)
- [核心功能](#核心功能)
- [差异化亮点](#差异化亮点)
- [快速开始](#快速开始)
- [环境变量](#环境变量)
- [API 接口](#api-接口)
- [项目结构](#项目结构)
- [浏览器扩展](#浏览器扩展)
- [PWA 支持](#pwa-支持)
- [许可证](#许可证)

---

## 项目简介

**ReadVault** 是一个轻量级的自托管稍后阅读（Read-It-Later）引擎。它允许你保存网页内容、全文搜索、高亮标注，并通过浏览器扩展一键收藏。整个项目仅依赖 Flask，HTTP 请求和 HTML 解析均使用 Python 标准库实现，真正做到零外部依赖、一键部署。

## 核心功能

| 功能 | 描述 |
|------|------|
| 📚 **书签管理** | 添加/编辑/删除/归档书签，支持标签、文件夹、收藏 |
| 📖 **全文提取** | 纯标准库实现网页正文提取（urllib + html.parser），无需外部依赖 |
| 🔍 **全文搜索** | SQLite FTS5 实现全文搜索，支持标题/内容/标签搜索 |
| ✏️ **高亮标注** | 在保存的网页内容上做高亮标注和笔记 |
| 📡 **RSS 输出** | 生成 RSS feed，可订阅最新保存的书签 |
| 🧩 **浏览器扩展** | Chrome/Firefox 扩展，一键保存当前页面（Manifest V3） |
| 📱 **PWA 支持** | 渐进式 Web 应用，支持离线访问 |
| 🌙 **暗色/亮色主题** | 一键切换暗色和亮色主题 |
| ⚡ **RESTful API** | 完整的 API 接口，支持第三方集成 |
| 📊 **数据统计** | 书签统计仪表盘 |

## 差异化亮点

- ✅ **零外部依赖**（仅 Flask），无需 Docker / Node / Redis
- ✅ **纯 Python 标准库**实现 HTTP 请求和 HTML 解析
- ✅ **内置全文搜索引擎**（SQLite FTS5）
- ✅ **浏览器扩展**支持一键保存
- ✅ **PWA 离线支持**
- ✅ **响应式设计**，完美适配移动端

## 快速开始

### 环境要求

- Python 3.8 或更高版本
- pip（Python 包管理器）

### 安装步骤

```bash
# 克隆仓库
git clone https://github.com/gitstq/ReadVault.git
cd ReadVault

# 安装依赖
pip install -r requirements.txt

# 启动服务
python run.py
```

启动后访问 **http://localhost:5000** 即可使用。

## 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `HOST` | 监听地址 | `0.0.0.0` |
| `PORT` | 端口 | `5000` |
| `SECRET_KEY` | Flask 密钥 | — |
| `DEBUG` | 调试模式 | `false` |
| `SITE_TITLE` | 站点标题 | `ReadVault` |
| `PER_PAGE` | 每页显示数量 | `25` |

可通过 `.env` 文件或直接设置环境变量进行配置。参考 `.env.example` 获取示例配置。

## API 接口

ReadVault 提供完整的 RESTful API，支持第三方集成。

### 书签管理

| 方法 | 端点 | 描述 |
|------|------|------|
| `GET` | `/api/bookmarks` | 获取书签列表 |
| `POST` | `/api/bookmarks` | 创建书签 |
| `GET` | `/api/bookmarks/<id>` | 获取单个书签 |
| `PUT` | `/api/bookmarks/<id>` | 更新书签 |
| `DELETE` | `/api/bookmarks/<id>` | 删除书签 |
| `POST` | `/api/bookmarks/<id>/favorite` | 切换收藏状态 |
| `POST` | `/api/bookmarks/<id>/archive` | 切换归档状态 |

### 标签管理

| 方法 | 端点 | 描述 |
|------|------|------|
| `GET` | `/api/tags` | 获取标签列表 |
| `POST` | `/api/tags` | 创建标签 |
| `DELETE` | `/api/tags/<id>` | 删除标签 |
| `POST` | `/api/bookmarks/<id>/tags` | 添加标签到书签 |
| `DELETE` | `/api/bookmarks/<id>/tags/<tag_id>` | 移除书签标签 |

### 高亮标注

| 方法 | 端点 | 描述 |
|------|------|------|
| `GET` | `/api/highlights` | 获取高亮列表 |
| `POST` | `/api/highlights` | 创建高亮 |
| `DELETE` | `/api/highlights/<id>` | 删除高亮 |

### 搜索与统计

| 方法 | 端点 | 描述 |
|------|------|------|
| `GET` | `/api/search?q=<query>` | 全文搜索 |
| `GET` | `/api/stats` | 获取统计数据 |
| `GET` | `/api/settings` | 获取设置 |
| `PUT` | `/api/settings` | 更新设置 |
| `GET` | `/api/export` | 导出数据 |

## 项目结构

```
ReadVault/
├── readvault/               # 主应用包
│   ├── app.py               # 应用工厂
│   ├── models/              # 数据模型
│   │   └── database.py      # 数据库操作
│   ├── routes/              # 路由
│   │   ├── api.py           # API 路由
│   │   └── views.py         # 页面路由
│   ├── services/            # 业务逻辑
│   │   └── bookmark.py      # 书签服务
│   └── utils/               # 工具函数
│       ├── extractor.py     # 网页正文提取
│       └── search.py        # 全文搜索
├── extensions/              # 浏览器扩展
│   ├── manifest.json        # Manifest V3
│   ├── background.js        # 后台脚本
│   ├── content.js           # 内容脚本
│   ├── popup.html           # 弹出页面
│   └── popup.js             # 弹出逻辑
├── static/                  # 静态资源
│   ├── css/style.css        # 样式表
│   ├── js/app.js            # 前端逻辑
│   ├── manifest.json        # PWA 清单
│   └── sw.js                # Service Worker
├── templates/               # HTML 模板
├── tests/                   # 测试
├── run.py                   # 启动入口
├── requirements.txt         # 依赖清单
├── setup.py                 # 安装脚本
├── LICENSE                  # MIT 许可证
└── .env.example             # 环境变量示例
```

## 浏览器扩展

ReadVault 提供 Chrome 和 Firefox 浏览器扩展（Manifest V3），支持一键保存当前页面。

### 安装方法

**Chrome:**
1. 打开 `chrome://extensions/`
2. 开启「开发者模式」
3. 点击「加载已解压的扩展程序」
4. 选择 `extensions/` 目录

**Firefox:**
1. 打开 `about:debugging#/runtime/this-firefox`
2. 点击「临时加载附加组件」
3. 选择 `extensions/manifest.json`

## PWA 支持

ReadVault 支持渐进式 Web 应用（PWA），可添加到主屏幕并支持离线访问。

- 添加到主屏幕后，像原生应用一样使用
- Service Worker 缓存关键资源，支持离线访问
- 响应式布局，完美适配手机和平板

## 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

<h1 id="繁體中文">繁體中文</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Flask-Web_Framework-red.svg" alt="Flask" />
  <img src="https://img.shields.io/badge/SQLite-FTS5-orange.svg" alt="SQLite FTS5" />
</p>

<p align="center">
  <strong>ReadVault</strong> — 輕量級自託管稍後閱讀引擎<br/>
  <sub>零外部依賴 · 純 Python 標準庫 · 一鍵部署</sub>
</p>

<p align="center">
  <img src="https://via.placeholder.com/800x450?text=ReadVault+Screenshot" alt="ReadVault 截圖" width="800" />
</p>

---

## 目錄

- [專案簡介](#專案簡介)
- [核心功能](#核心功能)
- [差異化亮點](#差異化亮點)
- [快速開始](#快速開始)
- [環境變數](#環境變數)
- [API 介面](#api-介面)
- [專案結構](#專案結構)
- [瀏覽器擴充功能](#瀏覽器擴充功能)
- [PWA 支援](#pwa-支援)
- [授權條款](#授權條款)

---

## 專案簡介

**ReadVault** 是一個輕量級的自託管稍後閱讀（Read-It-Later）引擎。它允許你儲存網頁內容、全文搜尋、高亮標註，並透過瀏覽器擴充功能一鍵收藏。整個專案僅依賴 Flask，HTTP 請求和 HTML 解析均使用 Python 標準庫實現，真正做到零外部依賴、一鍵部署。

## 核心功能

| 功能 | 描述 |
|------|------|
| 📚 **書籤管理** | 新增/編輯/刪除/歸檔書籤，支援標籤、資料夾、收藏 |
| 📖 **全文提取** | 純標準庫實現網頁正文提取（urllib + html.parser），無需外部依賴 |
| 🔍 **全文搜尋** | SQLite FTS5 實現全文搜尋，支援標題/內容/標籤搜尋 |
| ✏️ **高亮標註** | 在儲存的網頁內容上做高亮標註和筆記 |
| 📡 **RSS 輸出** | 生成 RSS feed，可訂閱最新儲存的書籤 |
| 🧩 **瀏覽器擴充功能** | Chrome/Firefox 擴充功能，一鍵儲存當前頁面（Manifest V3） |
| 📱 **PWA 支援** | 漸進式 Web 應用，支援離線存取 |
| 🌙 **暗色/亮色主題** | 一鍵切換暗色和亮色主題 |
| ⚡ **RESTful API** | 完整的 API 介面，支援第三方整合 |
| 📊 **資料統計** | 書籤統計儀表板 |

## 差異化亮點

- ✅ **零外部依賴**（僅 Flask），無需 Docker / Node / Redis
- ✅ **純 Python 標準庫**實現 HTTP 請求和 HTML 解析
- ✅ **內建全文搜尋引擎**（SQLite FTS5）
- ✅ **瀏覽器擴充功能**支援一鍵儲存
- ✅ **PWA 離線支援**
- ✅ **響應式設計**，完美適配行動端

## 快速開始

### 環境需求

- Python 3.8 或更高版本
- pip（Python 套件管理器）

### 安裝步驟

```bash
# 複製倉庫
git clone https://github.com/gitstq/ReadVault.git
cd ReadVault

# 安裝依賴
pip install -r requirements.txt

# 啟動服務
python run.py
```

啟動後存取 **http://localhost:5000** 即可使用。

## 環境變數

| 變數名 | 說明 | 預設值 |
|--------|------|--------|
| `HOST` | 監聽位址 | `0.0.0.0` |
| `PORT` | 連接埠 | `5000` |
| `SECRET_KEY` | Flask 密鑰 | — |
| `DEBUG` | 除錯模式 | `false` |
| `SITE_TITLE` | 站點標題 | `ReadVault` |
| `PER_PAGE` | 每頁顯示數量 | `25` |

可透過 `.env` 檔案或直接設定環境變數進行配置。參考 `.env.example` 取得範例配置。

## API 介面

ReadVault 提供完整的 RESTful API，支援第三方整合。

### 書籤管理

| 方法 | 端點 | 描述 |
|------|------|------|
| `GET` | `/api/bookmarks` | 取得書籤列表 |
| `POST` | `/api/bookmarks` | 建立書籤 |
| `GET` | `/api/bookmarks/<id>` | 取得單個書籤 |
| `PUT` | `/api/bookmarks/<id>` | 更新書籤 |
| `DELETE` | `/api/bookmarks/<id>` | 刪除書籤 |
| `POST` | `/api/bookmarks/<id>/favorite` | 切換收藏狀態 |
| `POST` | `/api/bookmarks/<id>/archive` | 切換歸檔狀態 |

### 標籤管理

| 方法 | 端點 | 描述 |
|------|------|------|
| `GET` | `/api/tags` | 取得標籤列表 |
| `POST` | `/api/tags` | 建立標籤 |
| `DELETE` | `/api/tags/<id>` | 刪除標籤 |
| `POST` | `/api/bookmarks/<id>/tags` | 新增標籤到書籤 |
| `DELETE` | `/api/bookmarks/<id>/tags/<tag_id>` | 移除書籤標籤 |

### 高亮標註

| 方法 | 端點 | 描述 |
|------|------|------|
| `GET` | `/api/highlights` | 取得高亮列表 |
| `POST` | `/api/highlights` | 建立高亮 |
| `DELETE` | `/api/highlights/<id>` | 刪除高亮 |

### 搜尋與統計

| 方法 | 端點 | 描述 |
|------|------|------|
| `GET` | `/api/search?q=<query>` | 全文搜尋 |
| `GET` | `/api/stats` | 取得統計資料 |
| `GET` | `/api/settings` | 取得設定 |
| `PUT` | `/api/settings` | 更新設定 |
| `GET` | `/api/export` | 匯出資料 |

## 專案結構

```
ReadVault/
├── readvault/               # 主應用套件
│   ├── app.py               # 應用工廠
│   ├── models/              # 資料模型
│   │   └── database.py      # 資料庫操作
│   ├── routes/              # 路由
│   │   ├── api.py           # API 路由
│   │   └── views.py         # 頁面路由
│   ├── services/            # 業務邏輯
│   │   └── bookmark.py      # 書籤服務
│   └── utils/               # 工具函式
│       ├── extractor.py     # 網頁正文提取
│       └── search.py        # 全文搜尋
├── extensions/              # 瀏覽器擴充功能
│   ├── manifest.json        # Manifest V3
│   ├── background.js        # 背景腳本
│   ├── content.js           # 內容腳本
│   ├── popup.html           # 彈出頁面
│   └── popup.js             # 彈出邏輯
├── static/                  # 靜態資源
│   ├── css/style.css        # 樣式表
│   ├── js/app.js            # 前端邏輯
│   ├── manifest.json        # PWA 清單
│   └── sw.js                # Service Worker
├── templates/               # HTML 模板
├── tests/                   # 測試
├── run.py                   # 啟動入口
├── requirements.txt         # 依賴清單
├── setup.py                 # 安裝腳本
├── LICENSE                  # MIT 授權條款
└── .env.example             # 環境變數範例
```

## 瀏覽器擴充功能

ReadVault 提供 Chrome 和 Firefox 瀏覽器擴充功能（Manifest V3），支援一鍵儲存當前頁面。

### 安裝方法

**Chrome:**
1. 開啟 `chrome://extensions/`
2. 開啟「開發者模式」
3. 點擊「載入未封裝的擴充功能」
4. 選擇 `extensions/` 目錄

**Firefox:**
1. 開啟 `about:debugging#/runtime/this-firefox`
2. 點擊「暫時載入附加元件」
3. 選擇 `extensions/manifest.json`

## PWA 支援

ReadVault 支援漸進式 Web 應用（PWA），可新增到主畫面並支援離線存取。

- 新增到主畫面後，像原生應用一樣使用
- Service Worker 快取關鍵資源，支援離線存取
- 響應式佈局，完美適配手機和平板

## 授權條款

本專案基於 [MIT License](LICENSE) 開源。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

<h1 id="english">English</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Flask-Web_Framework-red.svg" alt="Flask" />
  <img src="https://img.shields.io/badge/SQLite-FTS5-orange.svg" alt="SQLite FTS5" />
</p>

<p align="center">
  <strong>ReadVault</strong> — Lightweight Self-Hosted Read-It-Later Engine<br/>
  <sub>Zero External Dependencies · Pure Python Standard Library · One-Click Deploy</sub>
</p>

<p align="center">
  <img src="https://via.placeholder.com/800x450?text=ReadVault+Screenshot" alt="ReadVault Screenshot" width="800" />
</p>

---

## Table of Contents

- [About](#about)
- [Core Features](#core-features)
- [Highlights](#highlights)
- [Quick Start](#quick-start)
- [Environment Variables](#environment-variables)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Browser Extension](#browser-extension)
- [PWA Support](#pwa-support)
- [License](#license)

---

## About

**ReadVault** is a lightweight, self-hosted Read-It-Later engine. It allows you to save web page content, perform full-text searches, highlight and annotate text, and save pages with one click via a browser extension. The entire project depends only on Flask — HTTP requests and HTML parsing are implemented using the Python standard library, achieving true zero external dependencies and one-click deployment.

## Core Features

| Feature | Description |
|---------|-------------|
| 📚 **Bookmark Management** | Add/edit/delete/archive bookmarks with tags, folders, and favorites |
| 📖 **Full-Text Extraction** | Web page content extraction using only the standard library (urllib + html.parser), no external dependencies |
| 🔍 **Full-Text Search** | Full-text search powered by SQLite FTS5, supporting title/content/tag search |
| ✏️ **Highlight & Annotate** | Highlight and annotate text on saved web pages |
| 📡 **RSS Output** | Generate RSS feed for subscribing to newly saved bookmarks |
| 🧩 **Browser Extension** | Chrome/Firefox extension for one-click page saving (Manifest V3) |
| 📱 **PWA Support** | Progressive Web App with offline access support |
| 🌙 **Dark/Light Theme** | Toggle between dark and light themes |
| ⚡ **RESTful API** | Complete API endpoints for third-party integration |
| 📊 **Statistics Dashboard** | Bookmark statistics and analytics |

## Highlights

- ✅ **Zero external dependencies** (Flask only), no Docker / Node / Redis required
- ✅ **Pure Python standard library** for HTTP requests and HTML parsing
- ✅ **Built-in full-text search engine** (SQLite FTS5)
- ✅ **Browser extension** for one-click saving
- ✅ **PWA offline support**
- ✅ **Responsive design**, perfectly adapted for mobile devices

## Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/ReadVault.git
cd ReadVault

# Install dependencies
pip install -r requirements.txt

# Start the server
python run.py
```

Visit **http://localhost:5000** after starting.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `HOST` | Listen address | `0.0.0.0` |
| `PORT` | Port | `5000` |
| `SECRET_KEY` | Flask secret key | — |
| `DEBUG` | Debug mode | `false` |
| `SITE_TITLE` | Site title | `ReadVault` |
| `PER_PAGE` | Items per page | `25` |

Configure via `.env` file or environment variables. See `.env.example` for a sample configuration.

## API Endpoints

ReadVault provides a complete RESTful API for third-party integration.

### Bookmark Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/bookmarks` | List bookmarks |
| `POST` | `/api/bookmarks` | Create a bookmark |
| `GET` | `/api/bookmarks/<id>` | Get a single bookmark |
| `PUT` | `/api/bookmarks/<id>` | Update a bookmark |
| `DELETE` | `/api/bookmarks/<id>` | Delete a bookmark |
| `POST` | `/api/bookmarks/<id>/favorite` | Toggle favorite |
| `POST` | `/api/bookmarks/<id>/archive` | Toggle archive |

### Tag Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/tags` | List tags |
| `POST` | `/api/tags` | Create a tag |
| `DELETE` | `/api/tags/<id>` | Delete a tag |
| `POST` | `/api/bookmarks/<id>/tags` | Add tag to bookmark |
| `DELETE` | `/api/bookmarks/<id>/tags/<tag_id>` | Remove tag from bookmark |

### Highlights

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/highlights` | List highlights |
| `POST` | `/api/highlights` | Create a highlight |
| `DELETE` | `/api/highlights/<id>` | Delete a highlight |

### Search & Statistics

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/search?q=<query>` | Full-text search |
| `GET` | `/api/stats` | Get statistics |
| `GET` | `/api/settings` | Get settings |
| `PUT` | `/api/settings` | Update settings |
| `GET` | `/api/export` | Export data |

## Project Structure

```
ReadVault/
├── readvault/               # Main application package
│   ├── app.py               # Application factory
│   ├── models/              # Data models
│   │   └── database.py      # Database operations
│   ├── routes/              # Routes
│   │   ├── api.py           # API routes
│   │   └── views.py         # View routes
│   ├── services/            # Business logic
│   │   └── bookmark.py      # Bookmark service
│   └── utils/               # Utilities
│       ├── extractor.py     # Web content extractor
│       └── search.py        # Full-text search
├── extensions/              # Browser extension
│   ├── manifest.json        # Manifest V3
│   ├── background.js        # Background script
│   ├── content.js           # Content script
│   ├── popup.html           # Popup page
│   └── popup.js             # Popup logic
├── static/                  # Static assets
│   ├── css/style.css        # Stylesheet
│   ├── js/app.js            # Frontend logic
│   ├── manifest.json        # PWA manifest
│   └── sw.js                # Service Worker
├── templates/               # HTML templates
├── tests/                   # Tests
├── run.py                   # Entry point
├── requirements.txt         # Dependencies
├── setup.py                 # Setup script
├── LICENSE                  # MIT License
└── .env.example             # Environment variables example
```

## Browser Extension

ReadVault provides Chrome and Firefox browser extensions (Manifest V3) for one-click page saving.

### Installation

**Chrome:**
1. Open `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select the `extensions/` directory

**Firefox:**
1. Open `about:debugging#/runtime/this-firefox`
2. Click "Load Temporary Add-on"
3. Select `extensions/manifest.json`

## PWA Support

ReadVault supports Progressive Web App (PWA) functionality — add it to your home screen for offline access.

- Use like a native app after adding to the home screen
- Service Worker caches critical resources for offline access
- Responsive layout, perfectly adapted for phones and tablets

## License

This project is open-sourced under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
