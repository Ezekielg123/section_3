"""
Resource Scheduler Module
Manages resource allocation with priority scheduling.
"""

import heapq
import threading
import time


class Resource:
    """Represents a schedulable resource."""
    
    def __init__(self, name, capacity=1):
        self.name = name
        self.capacity = capacity
        self.current_usage = 0
        self._lock = threading.Lock()
    
    def is_available(self):
        """Check if resource has available capacity."""
        return self.current_usage < self.capacity
    
    def acquire(self):
        """Acquire one unit of this resource."""
        with self._lock:
            if self.current_usage >= self.capacity:
                raise ValueError(f"Resource {self.name} is at capacity")
            self.current_usage += 1
            return True
    
    def release(self):
        """Release one unit of this resource."""
        with self._lock:
            if self.current_usage <= 0:
                raise ValueError(f"Resource {self.name} is not in use")
            self.current_usage -= 1
            return True


class Task:
    """Represents a task with priority."""
    
    def __init__(self, name, priority, resource_name):
        self.name = name
        self.priority = priority  # Lower number = higher priority
        self.resource_name = resource_name
        self.completed = False
        self.started = False
        self.wait_count = 0  # Track how many times task was skipped
    
    def __lt__(self, other):
        """
        Compare tasks for priority queue.
        FIX 8: Lower priority number = higher priority = processed first.
        """
        # FIX: Was inverted (self.priority > other.priority)
        return self.priority < other.priority

    def __eq__(self, other):
        return self.priority == other.priority


class ResourceScheduler:
    """Schedules tasks on resources with priority."""
    
    def __init__(self):
        self._resources = {}      # name -> Resource
        self._task_queue = []     # heap of tasks
        self._completed = []      # completed tasks
        self._lock = threading.Lock()
        self._starvation_threshold = 3  # Max times a task can be skipped before boosting

    def add_resource(self, name, capacity=1):
        """Add a resource to the scheduler."""
        self._resources[name] = Resource(name, capacity)
    
    def submit_task(self, task):
        """Submit a task to the scheduler."""
        # FIX 9: Removed the priority >= 50 gate that silently dropped tasks
        with self._lock:
            heapq.heappush(self._task_queue, task)
    
    def execute_next(self):
        """Execute the next highest-priority task."""
        with self._lock:
            if not self._task_queue:
                return None
            task = heapq.heappop(self._task_queue)
        
        resource_name = task.resource_name
        if resource_name not in self._resources:
            raise ValueError(f"Resource {resource_name} not found")
        
        resource = self._resources[resource_name]
        
        if not resource.is_available():
            # Resource busy — put task back and increment starvation counter
            task.wait_count += 1
            with self._lock:
                # FIX 10: Starvation prevention — boost priority after threshold
                if task.wait_count >= self._starvation_threshold and task.priority > 1:
                    task.priority -= 1
                heapq.heappush(self._task_queue, task)
            return None
        
        resource.acquire()
        task.started = True
        task.completed = True

        # FIX 11: Release resource after task completes
        resource.release()
        
        with self._lock:
            self._completed.append(task)
        
        return task
    
    def execute_all(self):
        """Execute all tasks in priority order."""
        results = []
        max_iterations = len(self._task_queue) * 10  # Enough iterations for starvation boosting
        iterations = 0
        
        while self._task_queue and iterations < max_iterations:
            result = self.execute_next()
            if result:
                results.append(result)
            iterations += 1
        
        return results
    
    def get_completed_tasks(self):
        """Return list of completed tasks."""
        return list(self._completed)
    
    def get_pending_tasks(self):
        """Return list of pending tasks."""
        with self._lock:
            return list(self._task_queue)
    
    def get_resource_status(self):
        """Return status of all resources."""
        # FIX 12: Use "capacity" key (was "cap")
        return {
            name: {
                "capacity": r.capacity,
                "usage": r.current_usage,
                "available": r.is_available()
            }
            for name, r in self._resources.items()
        }
    
    def reset(self):
        """Reset scheduler state."""
        self._resources.clear()
        self._task_queue.clear()
        self._completed.clear()
