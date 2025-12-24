#!/usr/bin/env python3
"""
AI-Powered Task Management System
Advanced task management with NLP-based prioritization, intelligent scheduling,
and comprehensive analytics dashboard.

Author: Sahil Rao
Version: 1.0.0
"""

import sqlite3
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import re
from collections import defaultdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TaskPriority(Enum):
    """Task priority levels"""
    CRITICAL = 5
    HIGH = 4
    MEDIUM = 3
    LOW = 2
    MINIMAL = 1


class TaskStatus(Enum):
    """Task status types"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


@dataclass
class Task:
    """Task data model"""
    id: str
    title: str
    description: str
    priority: TaskPriority
    status: TaskStatus
    deadline: datetime
    created_at: datetime
    updated_at: datetime
    category: str
    assigned_to: Optional[str] = None
    dependencies: List[str] = None
    estimated_hours: float = 0.0
    actual_hours: float = 0.0
    tags: List[str] = None


class NLPTaskAnalyzer:
    """NLP-based task analysis and prioritization"""

    PRIORITY_KEYWORDS = {
        TaskPriority.CRITICAL: ['urgent', 'critical', 'asap', 'emergency', 'blocking'],
        TaskPriority.HIGH: ['important', 'high', 'soon', 'priority'],
        TaskPriority.MEDIUM: ['medium', 'moderate', 'normal'],
        TaskPriority.LOW: ['low', 'optional', 'backlog', 'minor'],
    }

    CATEGORY_KEYWORDS = {
        'development': ['code', 'feature', 'bug', 'refactor', 'implementation'],
        'testing': ['test', 'qa', 'validation', 'verify'],
        'documentation': ['doc', 'readme', 'wiki', 'comment'],
        'deployment': ['deploy', 'release', 'production', 'launch'],
        'maintenance': ['maintain', 'update', 'upgrade', 'patch'],
    }

    def analyze_priority(self, text: str) -> TaskPriority:
        """Analyze text to determine task priority"""
        text_lower = text.lower()

        for priority, keywords in self.PRIORITY_KEYWORDS.items():
            if any(keyword in text_lower for keyword in keywords):
                return priority

        return TaskPriority.MEDIUM

    def analyze_category(self, text: str) -> str:
        """Analyze text to determine task category"""
        text_lower = text.lower()

        for category, keywords in self.CATEGORY_KEYWORDS.items():
            if any(keyword in text_lower for keyword in keywords):
                return category

        return 'general'

    def extract_tags(self, text: str) -> List[str]:
        """Extract tags from task description"""
        hashtag_pattern = r'#\w+'
        tags = re.findall(hashtag_pattern, text.lower())
        return [tag[1:] for tag in tags]  # Remove # symbol

    def estimate_deadline(self, priority: TaskPriority) -> datetime:
        """Estimate deadline based on priority"""
        days_map = {
            TaskPriority.CRITICAL: 1,
            TaskPriority.HIGH: 3,
            TaskPriority.MEDIUM: 7,
            TaskPriority.LOW: 14,
            TaskPriority.MINIMAL: 30,
        }
        days = days_map.get(priority, 7)
        return datetime.now() + timedelta(days=days)


class TaskDatabase:
    """SQLite database manager for tasks"""

    def __init__(self, db_path: str = 'tasks.db'):
        self.db_path = db_path
        self.conn = None
        self.init_database()

    def init_database(self):
        """Initialize database schema"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                priority INTEGER,
                status TEXT,
                deadline TEXT,
                created_at TEXT,
                updated_at TEXT,
                category TEXT,
                assigned_to TEXT,
                estimated_hours REAL,
                actual_hours REAL,
                tags TEXT
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS task_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT,
                action TEXT,
                timestamp TEXT,
                details TEXT,
                FOREIGN KEY(task_id) REFERENCES tasks(id)
            )
        ''')

        self.conn.commit()
        logger.info("Database initialized")

    def save_task(self, task: Task) -> bool:
        """Save task to database"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO tasks
                (id, title, description, priority, status, deadline, created_at,
                 updated_at, category, assigned_to, estimated_hours, actual_hours, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                task.id, task.title, task.description, task.priority.value,
                task.status.value, task.deadline.isoformat(), task.created_at.isoformat(),
                task.updated_at.isoformat(), task.category, task.assigned_to,
                task.estimated_hours, task.actual_hours, json.dumps(task.tags or [])
            ))
            self.conn.commit()
            logger.info(f"Task {task.id} saved")
            return True
        except Exception as e:
            logger.error(f"Error saving task: {e}")
            return False

    def get_task(self, task_id: str) -> Optional[Task]:
        """Retrieve task from database"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_task(row)
        except Exception as e:
            logger.error(f"Error retrieving task: {e}")
        return None

    def get_all_tasks(self) -> List[Task]:
        """Retrieve all tasks"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT * FROM tasks')
            return [self._row_to_task(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error retrieving tasks: {e}")
            return []

    def _row_to_task(self, row: Tuple) -> Task:
        """Convert database row to Task object"""
        return Task(
            id=row[0], title=row[1], description=row[2],
            priority=TaskPriority(row[3]), status=TaskStatus(row[4]),
            deadline=datetime.fromisoformat(row[5]),
            created_at=datetime.fromisoformat(row[6]),
            updated_at=datetime.fromisoformat(row[7]),
            category=row[8], assigned_to=row[9],
            estimated_hours=row[10], actual_hours=row[11],
            tags=json.loads(row[12]) if row[12] else []
        )

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


class TaskManager:
    """Main task management system"""

    def __init__(self, db_path: str = 'tasks.db'):
        self.db = TaskDatabase(db_path)
        self.nlp = NLPTaskAnalyzer()

    def create_task(self, title: str, description: str = "",
                   deadline: Optional[datetime] = None,
                   assigned_to: Optional[str] = None) -> Task:
        """Create a new task with AI analysis"""
        # Analyze priority and category from text
        priority = self.nlp.analyze_priority(f"{title} {description}")
        category = self.nlp.analyze_category(f"{title} {description}")
        tags = self.nlp.extract_tags(description)

        # Set deadline
        if deadline is None:
            deadline = self.nlp.estimate_deadline(priority)

        # Generate task ID
        task_id = hashlib.md5(f"{title}{datetime.now().isoformat()}".encode()).hexdigest()[:12]

        now = datetime.now()
        task = Task(
            id=task_id,
            title=title,
            description=description,
            priority=priority,
            status=TaskStatus.PENDING,
            deadline=deadline,
            created_at=now,
            updated_at=now,
            category=category,
            assigned_to=assigned_to,
            tags=tags
        )

        self.db.save_task(task)
        logger.info(f"Task created: {task.id}")
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """Retrieve a task"""
        return self.db.get_task(task_id)

    def list_tasks(self, status: Optional[TaskStatus] = None,
                   category: Optional[str] = None) -> List[Task]:
        """List tasks with optional filtering"""
        tasks = self.db.get_all_tasks()
        if status:
            tasks = [t for t in tasks if t.status == status]
        if category:
            tasks = [t for t in tasks if t.category == category]
        return sorted(tasks, key=lambda t: t.priority.value, reverse=True)

    def update_status(self, task_id: str, new_status: TaskStatus) -> bool:
        """Update task status"""
        task = self.db.get_task(task_id)
        if task:
            task.status = new_status
            task.updated_at = datetime.now()
            return self.db.save_task(task)
        return False

    def get_analytics(self) -> Dict:
        """Generate task analytics"""
        tasks = self.db.get_all_tasks()
        if not tasks:
            return {}

        analytics = {
            'total_tasks': len(tasks),
            'by_status': defaultdict(int),
            'by_priority': defaultdict(int),
            'by_category': defaultdict(int),
            'completion_rate': 0,
            'average_priority': 0,
        }

        priority_sum = 0
        for task in tasks:
            analytics['by_status'][task.status.value] += 1
            analytics['by_priority'][task.priority.name] += 1
            analytics['by_category'][task.category] += 1
            priority_sum += task.priority.value

        completed = analytics['by_status'].get('completed', 0)
        analytics['completion_rate'] = (completed / len(tasks)) * 100 if tasks else 0
        analytics['average_priority'] = priority_sum / len(tasks) if tasks else 0

        return dict(analytics)

    def close(self):
        """Close manager"""
        self.db.close()


if __name__ == "__main__":
    # Example usage
    manager = TaskManager()

    # Create sample tasks
    task1 = manager.create_task(
        title="Fix critical bug in authentication #urgent",
        description="Security vulnerability in login module needs immediate fix",
        assigned_to="dev_team"
    )

    task2 = manager.create_task(
        title="Write documentation for API",
        description="Complete API documentation and examples #documentation",
        assigned_to="docs_team"
    )

    # List tasks
    print("\nAll Tasks:")
    for task in manager.list_tasks():
        print(f"  [{task.priority.name}] {task.title} - {task.category}")

    # Get analytics
    print("\nAnalytics:")
    analytics = manager.get_analytics()
    for key, value in analytics.items():
        print(f"  {key}: {value}")

    manager.close()
