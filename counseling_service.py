import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from sqlalchemy import and_
from models import (
    SessionLocal, Employee, Counselor, CounselingAppointment,
    AppointmentStatus, StressRecord
)
from logger import log_system_event


class CounselingMatcher:
    def __init__(self):
        self.db = SessionLocal()
    
    def close(self):
        self.db.close()
    
    def _parse_specializations(self, specializations_str: str) -> List[str]:
        if not specializations_str:
            return []
        return [s.strip() for s in specializations_str.split(',') if s.strip()]
    
    def _calculate_match_score(self, counselor: Counselor, concern_type: str,
                               preferred_time: datetime = None,
                               employee_preferences: Dict = None) -> Tuple[float, Dict]:
        score = 0.0
        details = {}
        
        counselor_specs = self._parse_specializations(counselor.specializations)
        
        if concern_type and concern_type in counselor_specs:
            score += 40
            details['specialization_match'] = True
        else:
            details['specialization_match'] = False
        
        score += min(counselor.years_of_experience * 1.5, 20)
        details['experience_score'] = min(counselor.years_of_experience * 1.5, 20)
        
        score += counselor.rating * 4
        details['rating_score'] = counselor.rating * 4
        
        now = datetime.now()
        week_later = now + timedelta(days=7)
        existing_appointments = self.db.query(CounselingAppointment).filter(
            and_(
                CounselingAppointment.counselor_id == counselor.id,
                CounselingAppointment.status.in_([
                    AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED
                ]),
                CounselingAppointment.appointment_time >= now,
                CounselingAppointment.appointment_time <= week_later
            )
        ).count()
        
        availability_score = max(0, 30 - existing_appointments * 5)
        score += availability_score
        details['availability_score'] = availability_score
        details['weekly_appointments'] = existing_appointments
        
        if preferred_time:
            details['preferred_time'] = preferred_time.isoformat()
            score += 5
        
        score = min(score, 100)
        details['total_score'] = round(score, 2)
        
        return score, details
    
    def find_best_counselors(self, concern_type: str = None, 
                             preferred_time: datetime = None,
                             employee_preferences: Dict = None,
                             top_n: int = 5) -> List[Tuple[Counselor, float, Dict]]:
        counselors = self.db.query(Counselor).filter(
            Counselor.is_active == True
        ).all()
        
        if not counselors:
            return []
        
        scored_counselors = []
        for counselor in counselors:
            score, details = self._calculate_match_score(
                counselor, concern_type, preferred_time, employee_preferences
            )
            scored_counselors.append((counselor, score, details))
        
        scored_counselors.sort(key=lambda x: x[1], reverse=True)
        
        return scored_counselors[:top_n]
    
    def create_appointment(self, concern_type: str = None,
                           concern_description: str = None,
                           preferred_time: datetime = None,
                           employee_id: int = None,
                           is_anonymous: bool = True,
                           preferred_counselor_id: int = None) -> CounselingAppointment:
        anonymous_token = None
        if is_anonymous:
            anonymous_token = uuid.uuid4().hex
            employee_id = None
        
        if preferred_counselor_id:
            counselor = self.db.query(Counselor).filter(
                and_(Counselor.id == preferred_counselor_id, Counselor.is_active == True)
            ).first()
            if not counselor:
                raise ValueError(f'咨询师ID {preferred_counselor_id} 不存在或不可用')
            match_score, match_details = self._calculate_match_score(
                counselor, concern_type, preferred_time
            )
        else:
            best_matches = self.find_best_counselors(
                concern_type, preferred_time, top_n=1
            )
            if not best_matches:
                raise ValueError('没有可用的咨询师')
            counselor, match_score, match_details = best_matches[0]
        
        if preferred_time:
            appointment_time = preferred_time
        else:
            now = datetime.now()
            appointment_time = now + timedelta(days=1)
            appointment_time = appointment_time.replace(hour=14, minute=0, second=0, microsecond=0)
        
        appointment = CounselingAppointment(
            employee_id=employee_id,
            counselor_id=counselor.id,
            anonymous_token=anonymous_token,
            appointment_time=appointment_time,
            duration_minutes=60,
            concern_type=concern_type,
            concern_description=concern_description,
            status=AppointmentStatus.PENDING,
            match_score=round(match_score, 2),
            reminder_sent=False
        )
        
        self.db.add(appointment)
        self.db.commit()
        self.db.refresh(appointment)
        
        log_system_event(
            'counseling', 'create_appointment',
            f'创建心理咨询预约ID {appointment.id}，咨询师：{counselor.name}，'
            f'匹配度：{round(match_score, 2)}，匿名：{is_anonymous}',
            employee_id=employee_id,
            related_id=appointment.id,
            related_type='CounselingAppointment'
        )
        
        return appointment
    
    def confirm_appointment(self, appointment_id: int) -> Optional[CounselingAppointment]:
        appointment = self.db.query(CounselingAppointment).filter(
            CounselingAppointment.id == appointment_id
        ).first()
        
        if not appointment:
            return None
        
        appointment.status = AppointmentStatus.CONFIRMED
        self.db.commit()
        self.db.refresh(appointment)
        
        log_system_event(
            'counseling', 'confirm',
            f'心理咨询预约ID {appointment_id} 已确认',
            employee_id=appointment.employee_id,
            related_id=appointment.id,
            related_type='CounselingAppointment'
        )
        
        return appointment
    
    def send_reminders(self) -> List[CounselingAppointment]:
        now = datetime.now()
        reminder_window = now + timedelta(hours=24)
        
        appointments = self.db.query(CounselingAppointment).filter(
            and_(
                CounselingAppointment.status.in_([
                    AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED
                ]),
                CounselingAppointment.appointment_time <= reminder_window,
                CounselingAppointment.appointment_time > now,
                CounselingAppointment.reminder_sent == False
            )
        ).all()
        
        for appt in appointments:
            appt.reminder_sent = True
            
            log_system_event(
                'counseling', 'send_reminder',
                f'发送心理咨询预约提醒，预约ID {appt.id}，'
                f'时间：{appt.appointment_time}',
                employee_id=appt.employee_id,
                related_id=appt.id,
                related_type='CounselingAppointment'
            )
        
        if appointments:
            self.db.commit()
        
        return appointments
    
    def complete_appointment(self, appointment_id: int, satisfaction_score: int = None,
                             feedback: str = None, post_stress_score: float = None) -> Optional[CounselingAppointment]:
        appointment = self.db.query(CounselingAppointment).filter(
            CounselingAppointment.id == appointment_id
        ).first()
        
        if not appointment:
            return None
        
        appointment.status = AppointmentStatus.COMPLETED
        appointment.satisfaction_score = satisfaction_score
        appointment.feedback = feedback
        appointment.post_stress_score = post_stress_score
        
        self.db.commit()
        self.db.refresh(appointment)
        
        log_system_event(
            'counseling', 'complete',
            f'心理咨询预约ID {appointment_id} 已完成，满意度：{satisfaction_score}',
            employee_id=appointment.employee_id,
            related_id=appointment.id,
            related_type='CounselingAppointment'
        )
        
        return appointment
    
    def get_available_counselors(self, concern_type: str = None) -> List[Dict]:
        counselors = self.find_best_counselors(concern_type=concern_type, top_n=10)
        
        result = []
        for counselor, score, details in counselors:
            result.append({
                'id': counselor.id,
                'name': counselor.name,
                'specializations': self._parse_specializations(counselor.specializations),
                'years_of_experience': counselor.years_of_experience,
                'rating': counselor.rating,
                'match_score': round(score, 2),
                'match_details': details
            })
        
        return result
