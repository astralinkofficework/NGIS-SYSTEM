# NGIS-SYSTEM Language & Terminology Guide

**Version:** 1.0  
**Date:** 2026-12-23  
**Status:** Approved

---

## Overview

This guide establishes consistent terminology across all NGIS-SYSTEM portals. All page names, labels, and descriptions must follow these standards to ensure clarity and user understanding.

---

## Core Principles

### 1. Page Names Should Explain Purpose
- **Good:** "Exams & Results" - explains what users can do
- **Bad:** "Exams" - vague, doesn't explain purpose

### 2. Use Professional Terms When Accurate
- **Approved:** "Academic Calendar", "Class Management", "Teacher Assignments"
- **Avoid:** Overly technical terms that confuse users

### 3. Use Simple Language When Helpful
- **Approved:** "Home", "Student Services", "Change History"
- **Avoid:** "Dashboard Overview", "School Operations Hub"

### 4. Every Page Needs a Description
- Page title + short description = clear purpose
- Users should understand what they can do before clicking

---

## Approved Terminology by Portal

### Admin Portal

| Current Name | Approved Name | Description | Reason |
|--------------|---------------|-------------|--------|
| Dashboard Overview | Dashboard | Main administrative dashboard | "Overview" is redundant for dashboard |
| User Directory | User Management | Manage users, permissions, and access | "Directory" is vague |
| Assignment Management | Assignments & Tracking | Create and track assignments | Remove vague "Management" |
| Examination Schedule Monitor | Exam Schedule | Monitor exam schedules | "Monitor" is redundant |
| Grade Management | Grade Approval & Oversight | Approve grades and oversee records | Clarify approval workflow |

### Principal Portal

| Current Name | Approved Name | Description | Reason |
|--------------|---------------|-------------|--------|
| Executive Principal Dashboard | Dashboard | Main principal dashboard | "Executive" is redundant for principal |
| People & Students | Students | Student records and enrollment | Clearer focus |
| Classes & Cohorts | Class Management | Manage class structures | Simplified but clear |
| Student Profiles | Student Records | Official student register | "Records" is more accurate |
| Teacher Profiles | Teacher Profiles | Browse teacher records | Keep as is |
| Registration Approvals | Registration Approvals | Review enrollment forms | Keep as is |
| Academic Workspace | Academic Workspace | Daily academic briefings | Keep as is |
| Adjustment Requests | Adjustment Requests | Academic adjustment queue | Keep as is |
| Academic Departments | Academic Departments | Manage departments | Keep as is |
| Curriculum Subjects | Curriculum Subjects | Browse subjects | Keep as is |
| Teacher Assignments | Teacher Assignments | Assign teachers to classes | Keep as is |
| Timetable Builder | Timetable Builder | Edit class schedules | Keep as is |
| Academic Calendar | Academic Calendar | School-wide calendar | Keep as is |
| Examination Oversight | Exams & Results | Review exams and results | Clearer purpose |
| Student Results & Reports | Report Approval | Approve and publish reports | Focus on action |
| School Announcements | School Announcements | View/create announcements | Keep as is |
| Incident Reports | Incident Reports | View incident reports | Keep as is |
| Student Service Requests | Student Services | Service request processing | Simplified |
| School Information | School Information | View school profile | Keep as is |
| Data Dictionary | Data Dictionary | Browse data definitions | Keep as is |
| Lost & Found | Lost & Found | Manage lost items | Keep as is |
| Change History | Change History | Review audit log | Keep as is |

### Teacher Portal

| Current Name | Approved Name | Description | Reason |
|--------------|---------------|-------------|--------|
| Dashboard | Dashboard | Main teacher dashboard | Keep as is |
| My Profile | My Profile | View teacher profile | Keep as is |
| Assignments & Submissions | Assignments & Submissions | Student work evaluation | Keep as is |
| Academic Reports | Report Card Review | Review and grade reports | More specific |
| Examinations & Notices | Exams & Notices | Create and schedule exams | Simplified |
| Student Roster | Student Roster | View class roster | Keep as is |
| Notebook | Notebook | Digital teaching notebook | Keep as is |

### Student Portal

| Current Name | Approved Name | Description | Reason |
|--------------|---------------|-------------|--------|
| Dashboard | Dashboard | Main student dashboard | Keep as is |
| My Profile | My Profile | View student profile | Keep as is |
| Assignments & Tasks | Assignments & Tasks | View and submit work | Keep as is |
| My Results & Reports | My Grades | View academic grades | Simplified |
| View Timetable | Timetable | View class schedule | Remove redundant "View" |
| Notebook | Notebook | Digital student notebook | Keep as is |

---

## Status Badge Terminology

### Workflow Statuses

| Current | Approved | Context | Color |
|---------|----------|---------|-------|
| Pending | Awaiting Approval | Waiting for decision | Yellow (#967000) |
| Submitted | Received | Work received | Yellow (#967000) |
| Draft | In Progress | Work in progress | Yellow (#967000) |
| Graded | Scored | Evaluation complete | Green (#176B45) |
| Published | Published | Content published | Green (#176B45) |
| Approved | Approved | Request approved | Green (#176B45) |
| Rejected | Rejected | Request rejected | Red (#C62828) |
| Failed | Failed | Process failed | Red (#C62828) |
| Active | Active | Current status | Green (#176B45) |
| Inactive | Inactive | Not current | Neutral |
| Overdue | Overdue | Past deadline | Red (#C62828) |
| Late | Late | Submitted late | Red (#C62828) |

### Example Status Usage

```javascript
// Approved status usage
NGIS_STATUS.render('awaiting-approval') // Yellow badge
NGIS_STATUS.render('received')          // Yellow badge
NGIS_STATUS.render('in-progress')       // Yellow badge
NGIS_STATUS.render('scored')            // Green badge
NGIS_STATUS.render('published')         // Green badge
NGIS_STATUS.render('approved')          // Green badge
NGIS_STATUS.render('rejected')          // Red badge
NGIS_STATUS.render('failed')            // Red badge
NGIS_STATUS.render('active')            // Green badge
NGIS_STATUS.render('inactive')          // Neutral badge
NGIS_STATUS.render('overdue')           // Red badge
NGIS_STATUS.render('late')              // Red badge
```

---

## Button Label Standards

### Action Buttons

| Vague Name | Approved Name | Description |
|------------|---------------|-------------|
| Manage | Create & Manage | When creating/updating items |
| View | See | For passive viewing actions |
| Submit | Upload / Send | For file uploads and submissions |
| Approve | Sign Off | For final approval actions |
| Review | Examine | For detailed inspection |
| Process | Complete | For process completion |

### Button Examples

| Page | Current | Approved |
|------|---------|----------|
| Assignment | Manage Assignments | Create & Manage Assignments |
| Student | View Profile | See Profile |
| Report | Submit Report | Upload Report |
| Request | Approve Request | Sign Off on Request |
| Record | Review Record | Examine Record |

---

## Page Naming Conventions

### When to Use "Management"
Use "Management" only when users genuinely manage, create, update, or organize something.

**Approved:**
- Class Management
- Student Records Management
- Teacher Assignments Management

**Not Approved:**
- Dashboard Management (dashboard is for viewing, not managing)
- Profile Management (profile is for viewing your own)
- Report Viewing (use "Report Review" instead)

### When to Use "Management" - Don't Use It
If users can only view information without creating/updating, don't use "Management".

**Approved:**
- Exam Schedule (view only)
- Academic Calendar (view only)
- Change History (view only)

### When to Add Descriptions

Every main page should have a description that explains:

1. What information users can find
2. What actions they can perform
3. Who should use this page

**Example:**
```
Page Title: Class Management
Description: Manage class structures, enroll students, and configure schedules for the current academic term.
```

---

## English-Khmer Terminology Mapping

| English | Khmer (Approved) | Context | Notes |
|---------|------------------|---------|-------|
| Dashboard | ទូរទស្សន៍ (Touros) | All portals | Short, familiar term |
| Home | ផ្ទះ (Phtheah) | All portals | Simple, clear |
| Students | សិស្ស (Sis) | Student portal | Professional term |
| Student Records | ប័ណ្ណសិស្ស (Bannea Sis) | Admin/Principal | Official records |
| Teacher | គ្រូ (Kru) | Teacher portal | Respectful term |
| Teacher Profiles | ប្រវត្តិគ្រូ (Prolap Kru) | Principal | Profile information |
| Class | ថ្នាក់ (Thnaak) | All portals | Common term |
| Class Management | ការគ្រប់គ្រងថ្នាក់ (Kar Krobp Kam Thnaak) | Admin/Principal | Full term |
| Assignments | ការបង្ហាញ (Karn Ponghan) | All portals | Student work |
| Exams | ការសាកល្បង (Karn Sakalpang) | All portals | Testing |
| Exams & Results | ការសាកល្បងនិងលទ្ធផល (Karn Sakalpang neak Lort Phol) | Principal | Full term |
| Grades | ពិន្ទុ (Pintu) | Student | Scores |
| Reports | របាយការណ៍ (Robaykarane) | All portals | Official documents |
| Profile | ប្រវត្តិ (Prolap) | All portals | Personal information |
| Schedule | ផែនការ (Phnek Kar) | All portals | Timetable |
| Calendar | ปฏិទិន (Pethoteah) | All portals | Dates and events |
| Announcements | សារជាតិ (Saracheat) | All portals | Official messages |
| Services | សេវាកម្ម (Seveakom) | All portals | Student services |
| Incidents | ការណ្តាល (Karandal) | All portals | Incident reports |
| Requests | សំណើ (Samnea) | All portals | Request forms |
| History | ប្រវត្តិសាស្ត្រ (Prolapsat) | All portals | Change history |

**Note:** Khmer translations use professional terms from the Ministry of Education. Do not translate terms literally word-for-word.

---

## Consistency Rules

### Across All Portals

| Concept | Approved Term | Portal Variations |
|---------|---------------|-------------------|
| Student record | Student Records | Admin, Principal |
| Grade viewing | My Grades | Student |
| Exam viewing | Exams & Results | Principal |
| Schedule viewing | Timetable | Student |
| Profile viewing | My Profile | Teacher, Student |

### Portal-Specific Terms

| Concept | Admin/Principal | Teacher | Student |
|---------|-----------------|---------|---------|
| Student records | Student Records | - | My Profile |
| Grade viewing | Report Approval | Assignments & Submissions | My Grades |
| Exam viewing | Exams & Results | Exams & Notices | - |
| Schedule viewing | Timetable Builder | - | Timetable |

---

## Page Title Format

### Format
```
Page Title
Short description of what users can find and do here.
```

### Examples

```
Dashboard
Main administrative dashboard with KPIs, agendas, and activity feed.

Class Management
Manage class structures, enroll students, and configure schedules.

Exams & Results
Review teacher exam schedules, approve/reject, and publish results.

Report Approval
Review uploaded academic reports, approve grades, and publish results.

Student Services
View and approve student service requests (transcripts, verification letters).
```

---

## Implementation Requirements

### 1. Page Headers
Every page must have:
- Clear `<h1>` title matching approved name
- Short description below title
- Section headings explaining content

### 2. Sidebar Labels
Sidebar labels must use approved terminology without "Management" suffix unless actual management is performed.

### 3. Button Labels
All buttons must follow "Verb + Object" pattern:
- Create Assignment
- View Profile
- Approve Request
- Submit Report

### 4. Form Labels
Form field labels must be clear and descriptive:
- Use natural language
- Mark required fields
- Provide helpful placeholders

---

## Testing Checklist

### Terminology Audit
- [ ] All page titles use approved names
- [ ] All sidebar labels match approved terminology
- [ ] All button labels follow "Verb + Object" pattern
- [ ] All status badges use approved terminology
- [ ] All form labels are clear and descriptive

### Cross-Portal Consistency
- [ ] Same concepts use same terms across portals
- [ ] Portal-specific terms are appropriate
- [ ] No confusing abbreviations
- [ ] No inconsistent naming

### Mobile Testing
- [ ] Sidebar labels fit on mobile
- [ ] Bottom navigation labels are clear
- [ ] Page headers wrap correctly
- [ ] No text overflow

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-23 | Initial approved terminology |

---

## References

- `docs/audit/global-page-language-audit.md` - Full language audit documentation
- `AGENTS.md` - Global design standards
- `docs/design-system/principal-navigation-standard.md` - Principal navigation standards
- `docs/TABLE-DESIGN-SYSTEM.md` - Table design standards

---

## Questions?

For questions about terminology or to propose changes:
1. Document the issue in `docs/audit/` folder
2. Propose replacement term
3. Update this guide
4. Update all affected pages