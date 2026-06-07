"""
Stress test script for Employee Mental Health Monitoring System
Usage:
    pip install locust
    locust -f stress_test.py --host=http://localhost:8000
Or run without web UI:
    locust -f stress_test.py --host=http://localhost:8000 --headless -u 100 -r 10 -t 5m
"""
from locust import HttpUser, task, between, events
import json


class MentalHealthUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        """Login before running tasks"""
        response = self.client.post(
            "/api/auth/login",
            data={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            token = response.json()["access_token"]
            self.headers = {"Authorization": f"Bearer {token}"}
        else:
            self.headers = {}
    
    @task(3)
    def get_dashboard(self):
        """Get dashboard stats - high frequency"""
        with self.client.get(
            "/api/dashboard/stats",
            headers=self.headers,
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Got status code {response.status_code}")
    
    @task(2)
    def get_employees(self):
        """Get employee list"""
        with self.client.get(
            "/api/employees?page=1&page_size=20",
            headers=self.headers,
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Got status code {response.status_code}")
    
    @task(2)
    def get_stress_ranking(self):
        """Get stress ranking"""
        with self.client.get(
            "/api/stress/ranking?page=1&page_size=20",
            headers=self.headers,
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Got status code {response.status_code}")
    
    @task(1)
    def get_care_tasks(self):
        """Get care tasks"""
        with self.client.get(
            "/api/care-tasks?page=1&page_size=20",
            headers=self.headers,
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Got status code {response.status_code}")
    
    @task(1)
    def get_counselors(self):
        """Get counselors"""
        with self.client.get(
            "/api/counseling/counselors",
            headers=self.headers,
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Got status code {response.status_code}")
    
    @task(1)
    def get_weekly_reports(self):
        """Get weekly reports"""
        with self.client.get(
            "/api/reports/weekly",
            headers=self.headers,
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Got status code {response.status_code}")
    
    @task(1)
    def get_department_stats(self):
        """Get department stress stats"""
        with self.client.get(
            "/api/stress/department-stats",
            headers=self.headers,
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Got status code {response.status_code}")


@events.init.add_listener
def on_locust_init(environment, **kwargs):
    print("=" * 60)
    print("  Employee Mental Health System - Stress Test")
    print("=" * 60)
    print("  Base URL:", environment.host)
    print("  Press Ctrl+C to stop")
    print("=" * 60)
