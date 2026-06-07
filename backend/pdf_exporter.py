import os
from datetime import date, datetime
from typing import Dict, List
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io

from backend.config import settings


class PDFExporter:
    def __init__(self):
        self._setup_fonts()
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()
    
    def _setup_fonts(self):
        try:
            font_paths = [
                "C:/Windows/Fonts/msyh.ttc",
                "C:/Windows/Fonts/simhei.ttf",
                "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                "/System/Library/Fonts/PingFang.ttc"
            ]
            
            font_loaded = False
            for path in font_paths:
                if os.path.exists(path):
                    try:
                        pdfmetrics.registerFont(TTFont('ChineseFont', path))
                        font_loaded = True
                        break
                    except:
                        continue
            
            if not font_loaded:
                self.chinese_font = 'Helvetica'
            else:
                self.chinese_font = 'ChineseFont'
        except:
            self.chinese_font = 'Helvetica'
    
    def _create_custom_styles(self):
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontName=self.chinese_font,
            fontSize=18,
            spaceAfter=20,
            alignment=1
        )
        self.heading_style = ParagraphStyle(
            'CustomHeading',
            parent=self.styles['Heading2'],
            fontName=self.chinese_font,
            fontSize=14,
            spaceBefore=15,
            spaceAfter=10
        )
        self.normal_style = ParagraphStyle(
            'CustomNormal',
            parent=self.styles['Normal'],
            fontName=self.chinese_font,
            fontSize=10,
            spaceAfter=6
        )
    
    def _create_chart(self, data: Dict, chart_type: str, title: str) -> bytes:
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        
        fig, ax = plt.subplots(figsize=(8, 4))
        
        if chart_type == 'bar':
            categories = list(data.keys())
            values = list(data.values())
            bars = ax.bar(categories, values, color='#4A90E2', alpha=0.8)
            ax.set_ylabel('数值')
            for bar, val in zip(bars, values):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                       f'{val:.1f}', ha='center', fontsize=9)
        
        elif chart_type == 'pie':
            labels = list(data.keys())
            values = list(data.values())
            if sum(values) > 0:
                colors_list = ['#95E1D3', '#FCE38A', '#F38181', '#AA96DA', '#6C5CE7']
                ax.pie(values, labels=labels, autopct='%1.1f%%', colors=colors_list[:len(values)])
            else:
                ax.text(0.5, 0.5, '暂无数据', ha='center', va='center')
                ax.axis('off')
        
        elif chart_type == 'line':
            x_labels = list(data.keys())
            y_values = list(data.values())
            ax.plot(x_labels, y_values, marker='o', linewidth=2, color='#FF6B6B')
            ax.fill_between(x_labels, y_values, alpha=0.2, color='#FF6B6B')
            ax.set_ylabel('指数')
            for i, v in enumerate(y_values):
                ax.text(i, v + 1, f'{v:.1f}', ha='center', fontsize=9)
        
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.grid(axis='y', alpha=0.3)
        plt.xticks(rotation=30, ha='right')
        
        buf = io.BytesIO()
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        plt.close()
        
        return buf.getvalue()
    
    def generate_weekly_report_pdf(self, report_data: Dict, dept_name: str = '全体部门') -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'weekly_report_{dept_name}_{timestamp}.pdf'
        filepath = os.path.join(settings.REPORT_DIR, filename)
        
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        
        story.append(Paragraph('员工心理健康周报告', self.title_style))
        story.append(Paragraph(f'部门：{dept_name}', self.normal_style))
        story.append(Paragraph(f'报告周期：{report_data.get("week_start", "")} 至 {report_data.get("week_end", "")}', self.normal_style))
        story.append(Paragraph(f'生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', self.normal_style))
        story.append(Spacer(1, 0.5*cm))
        
        story.append(Paragraph('一、核心指标概览', self.heading_style))
        
        summary_data = [
            ['指标', '数值', '备注'],
            ['员工总数', str(report_data.get('total_employees', 0)), '人'],
            ['平均压力指数', f'{report_data.get("avg_stress_score", 0):.2f}', '0-100分'],
            ['低压人数', str(report_data.get('low_count', 0)), '0-30分'],
            ['中压人数', str(report_data.get('medium_count', 0)), '30-60分'],
            ['高压人数', str(report_data.get('high_count', 0)), '60-85分'],
            ['危急人数', str(report_data.get('critical_count', 0)), '85-100分'],
            ['高危占比', f'{report_data.get("high_risk_ratio", 0)*100:.2f}%', '高压+危急'],
            ['干预完成率', f'{report_data.get("intervention_completion_rate", 0)*100:.2f}%', '关怀任务'],
        ]
        
        t = Table(summary_data, colWidths=[6*cm, 4*cm, 5*cm])
        t.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A90E2')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F7FA')])
        ]))
        story.append(t)
        story.append(Spacer(1, 0.8*cm))
        
        story.append(Paragraph('二、压力等级分布', self.heading_style))
        level_data = {
            '低压': report_data.get('low_count', 0),
            '中压': report_data.get('medium_count', 0),
            '高压': report_data.get('high_count', 0),
            '危急': report_data.get('critical_count', 0)
        }
        chart_img = self._create_chart(level_data, 'pie', '压力等级分布')
        story.append(Image(io.BytesIO(chart_img), width=14*cm, height=7*cm))
        story.append(Spacer(1, 0.5*cm))
        
        if 'department_stats' in report_data:
            story.append(Paragraph('三、各部门压力对比', self.heading_style))
            dept_stats = report_data['department_stats']
            dept_chart_data = {d['name']: d.get('avg_score', 0) for d in dept_stats}
            if dept_chart_data:
                chart_img = self._create_chart(dept_chart_data, 'bar', '各部门平均压力指数')
                story.append(Image(io.BytesIO(chart_img), width=15*cm, height=7*cm))
        
        story.append(Spacer(1, 1*cm))
        story.append(Paragraph('四、说明与建议', self.heading_style))
        story.append(Paragraph('1. 本报告基于员工考勤、绩效、请假、工单等数据自动计算生成。', self.normal_style))
        story.append(Paragraph('2. 压力指数仅供参考，具体情况请结合EAP专员评估。', self.normal_style))
        story.append(Paragraph('3. 高危员工请优先安排一对一关怀访谈。', self.normal_style))
        story.append(Paragraph('4. 建议定期组织团队减压活动，关注员工心理健康。', self.normal_style))
        
        doc.build(story)
        return filepath
    
    def generate_monthly_report_pdf(self, report_data: Dict) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'monthly_report_{report_data.get("year", "")}_{report_data.get("month", "")}_{timestamp}.pdf'
        filepath = os.path.join(settings.REPORT_DIR, filename)
        
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        
        story.append(Paragraph('员工心理健康月度分析报告', self.title_style))
        story.append(Paragraph(f'报告周期：{report_data.get("year", "")}年{report_data.get("month", "")}月', self.normal_style))
        story.append(Paragraph(f'生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', self.normal_style))
        story.append(Spacer(1, 0.5*cm))
        
        story.append(Paragraph('一、干预效果概览', self.heading_style))
        
        effect_data = [
            ['指标', '数值', '说明'],
            ['平均压力指数', f'{report_data.get("avg_stress_score", 0):.2f}', '全员均值'],
            ['咨询后压力降级率', f'{report_data.get("stress_downgrade_rate", 0)*100:.2f}%', '咨询后压力下降比例'],
            ['平均满意度评分', f'{report_data.get("avg_satisfaction_score", 0):.2f}', '1-5分'],
            ['关怀干预任务数', str(report_data.get("total_interventions", 0)), '本月累计'],
            ['心理咨询会话数', str(report_data.get("total_counseling_sessions", 0)), '本月累计'],
        ]
        
        t = Table(effect_data, colWidths=[5*cm, 4*cm, 6*cm])
        t.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6C5CE7')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F7FA')])
        ]))
        story.append(t)
        story.append(Spacer(1, 0.8*cm))
        
        story.append(Paragraph('二、服务分布', self.heading_style))
        service_data = {
            '关怀干预': report_data.get('total_interventions', 0),
            '心理咨询': report_data.get('total_counseling_sessions', 0)
        }
        chart_img = self._create_chart(service_data, 'pie', '本月服务类型分布')
        story.append(Image(io.BytesIO(chart_img), width=12*cm, height=6*cm))
        story.append(Spacer(1, 0.5*cm))
        
        if 'trend_data' in report_data:
            story.append(Paragraph('三、压力趋势分析', self.heading_style))
            trend_data = report_data['trend_data']
            chart_img = self._create_chart(trend_data, 'line', '月度压力指数趋势')
            story.append(Image(io.BytesIO(chart_img), width=15*cm, height=7*cm))
        
        story.append(Spacer(1, 1*cm))
        story.append(Paragraph('四、下月工作建议', self.heading_style))
        story.append(Paragraph('1. 持续关注高压部门和高危员工的心理状态。', self.normal_style))
        story.append(Paragraph('2. 优化心理咨询预约流程，缩短等待时间。', self.normal_style))
        story.append(Paragraph('3. 针对高频问题开展专题心理讲座。', self.normal_style))
        story.append(Paragraph('4. 加强EAP专员培训，提升专业服务能力。', self.normal_style))
        story.append(Paragraph('5. 定期收集员工反馈，持续改进服务质量。', self.normal_style))
        
        doc.build(story)
        return filepath
    
    def generate_intervention_export_pdf(self, records: List[Dict]) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'intervention_records_{timestamp}.pdf'
        filepath = os.path.join(settings.REPORT_DIR, filename)
        
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            rightMargin=1.5*cm,
            leftMargin=1.5*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        story.append(Paragraph('干预记录明细表', self.title_style))
        story.append(Paragraph(f'导出时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', self.normal_style))
        story.append(Paragraph(f'记录数量：{len(records)} 条', self.normal_style))
        story.append(Spacer(1, 0.5*cm))
        
        if records:
            table_data = [['员工工号', '员工姓名', '部门', '压力指数', '等级', '状态', '分配时间']]
            for r in records[:50]:
                table_data.append([
                    str(r.get('员工工号', '')),
                    str(r.get('员工姓名', '')),
                    str(r.get('部门', '')),
                    str(r.get('压力指数', '')),
                    str(r.get('压力等级', '')),
                    str(r.get('状态', '')),
                    str(r.get('分配时间', ''))[:16]
                ])
            
            t = Table(table_data, colWidths=[2.2*cm, 2*cm, 2.5*cm, 2*cm, 1.5*cm, 2*cm, 3.5*cm])
            t.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2D3436')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F9FA')])
            ]))
            story.append(t)
            
            if len(records) > 50:
                story.append(Spacer(1, 0.3*cm))
                story.append(Paragraph(f'* 注：共{len(records)}条记录，此处显示前50条，完整数据请查看Excel导出。', self.normal_style))
        else:
            story.append(Paragraph('暂无符合条件的记录', self.normal_style))
        
        doc.build(story)
        return filepath
