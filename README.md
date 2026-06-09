# Timetable Scheduler / 智能课表排程系统

## 中文说明

这是一个基于 Django 的大学课表自动排程系统。系统使用遗传算法为专业班级生成课表，并检查教师时间冲突、班级时间冲突、教室容量、课程所属专业等约束。当前版本增加了课程组约束、学生课表输出、完成率统计和运行截图，更适合作为简历项目展示。

### 项目亮点

- 遗传算法生成课表：通过种群、交叉、变异和适应度评估寻找可用排课方案。
- 课程组约束：学生选择一个课程组后，只需完整修读组内一门课程。
- 学生课表输出：除班级网格课表外，新增按学生班级整理的课程明细表。
- 教室容量约束：每门课的最大学生人数必须小于或等于教室容量。
- 完成率统计：展示已排课程数、需求课程数、完成率、约束通过率、冲突数和 fitness。
- 稳定 demo 输出：固定演示随机种子，并在多代未提升时提前停止，避免页面长时间等待。

### 约束说明

| 类型 | 约束 |
| --- | --- |
| 硬约束 | 同一班级同一时间不能有多门课 |
| 硬约束 | 同一教师同一时间不能被安排到多个班级 |
| 硬约束 | 课程人数不能超过教室容量 |
| 硬约束 | 同一课程组内，学生只需选择并完成一门课程 |
| 软约束 | 课程按专业/班级需求分配 |
| 软约束 | 每周课程尽量均匀覆盖 |

### 最终效果如何呈现

系统首页提供课表生成入口；登录后可以维护教师、教室、时间段、课程、课程组、专业和班级。点击生成课表后，页面会展示统计卡片、课程组规则、教室容量规则、班级网格课表，以及学生视角的课程清单。

### 文件作用

| 路径 | 作用 |
| --- | --- |
| `manage.py` | Django 命令入口，用于迁移、启动服务和创建管理员账号 |
| `Scheduler/settings.py` | 项目配置，包含数据库、静态文件、登录跳转和密钥读取逻辑 |
| `Scheduler/urls.py` | 全局 URL 路由，挂载后台、登录和应用路由 |
| `Scheduler/wsgi.py` | WSGI 部署入口 |
| `SchedulerApp/models.py` | 数据模型：教室、教师、时间段、课程、课程组、专业、班级 |
| `SchedulerApp/views.py` | 页面视图和遗传算法核心逻辑 |
| `SchedulerApp/forms.py` | Django 表单，负责新增课程、课程组、教室等数据 |
| `SchedulerApp/urls.py` | 应用内页面和 API 路由 |
| `SchedulerApp/admin.py` | Django Admin 注册 |
| `SchedulerApp/templatetags/index.py` | 模板辅助函数，用于导航高亮、字典读取和课表单元格渲染 |
| `SchedulerApp/migrations/` | 数据库迁移文件，包含课程组模型和示例课程组 |
| `templates/base.html` | 全站布局和导航栏 |
| `templates/index.html` | 首页和生成课表入口 |
| `templates/timetable.html` | 课表结果、约束说明、完成率统计和学生课表输出 |
| `templates/*Add.html` | 各类数据新增页面 |
| `templates/*Edit.html` | 各类数据查看/删除页面 |
| `templates/registration/login.html` | 登录页面 |
| `templates/errors/` | 404 和 500 错误页面 |
| `static/CSS/style.css` | 主站样式 |
| `static/CSS/login.css` | 登录页样式 |
| `static/js/script.js` | 生成课表时的进度轮询脚本 |
| `static/img/` | 页面静态图片 |
| `assets/` | `collectstatic` 输出目录和 README 展示截图 |
| `db.sqlite3` | 示例 SQLite 数据库 |
| `requirements.txt` | Python 依赖 |
| `LICENSE` | 开源许可证 |

### 本地运行

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

打开 `http://127.0.0.1:8000/`，登录后进入数据维护页面并生成课表。

本地演示默认开启 `DJANGO_DEBUG=True`，方便 Django 开发服务器加载静态文件。生产环境请设置 `DJANGO_DEBUG=False`，并通过 `DJANGO_SECRET_KEY` 或 `secret_key.txt` 配置真实密钥，不要使用 demo fallback key。

## English

Timetable Scheduler is a Django-based university timetable generator. It uses a genetic algorithm to create class schedules while checking instructor conflicts, section time conflicts, room capacity, department-course mapping, and course group requirements.

### Highlights

- Genetic algorithm scheduling with population initialization, crossover, mutation, and fitness scoring.
- Course group constraint: after a student selects one course group, only one complete course inside that group is required.
- Student timetable output in addition to the section grid timetable.
- Room capacity validation: course maximum enrollment must fit the assigned room.
- Completion statistics: scheduled classes, requested classes, completion rate, constraint pass rate, conflicts, and fitness.
- Stable demo behavior with a fixed random seed and stagnation-based early stop.

### How It Looks

The home page provides the timetable generation entry point. After login, users can manage instructors, rooms, meeting times, courses, course groups, departments, and sections. The generated timetable page shows constraint cards, completion metrics, class timetable grids, and student-facing timetable details.

### Run Locally

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`, log in, maintain the input data, and generate the timetable.

## Screenshots / 运行截图

### Home / 首页

![Home](./assets/img/resume-home.png)

### Course Group Constraint / 课程组约束

![Course groups](./assets/img/resume-course-groups.png)

### Timetable, Metrics, and Student Output / 课表、统计与学生输出

![Generated timetable](./assets/img/resume-timetable.png)
