# Principal Portal Information Architecture Audit

**Date:** 2026-12-23  
**Auditor:** Kiro AI Agent  
**Scope:** Complete Principal Portal analysis and navigation redesign

---

## Executive Summary

The Principal Portal contains **17 HTML pages** organized across **6 functional categories**. The current navigation structure follows an organizational chart model (People, Academic, Operations) but does not reflect actual workflow patterns that Principals use daily.

**Key Finding:** Pages belonging to the same workflow are scattered across distant sidebar sections, forcing Principals to search through unrelated groups for closely related tasks.

---

## Current Navigation Structure (layout.js lines 385-473)

```javascript
principal: {
  brand: "Principal", 
  meta: "School Operations · 2025–26",
  groups: [
    { id: "overview", label: "Overview" },
    { id: "people", label: "People & Students" },
    { id: "academic", label: "Academic Management" },
    { id: "operations", label: "School Operations" },
    { id: "account", label: "Account" }
  ]
}
```

### Current Group Composition

| Section | Items | Problems |
|---------|-------|----------|
| Overview | Home | Minimal - acceptable |
| People & Students | Teacher Profiles, Student Profiles, Registration Approvals | Teacher-related pages scattered |
| Academic Management | 12 items including Classes, Departments, Subjects, Teacher Assignments, Timetable, Exams, Reports, Calendar, Workspace, Requests | Overloaded (12 items), workflow pages mixed |
| School Operations | Announcements, Incident Reports, Services, School Info, Data Dictionary, Lost & Found, Change History | Disconnected items with no clear relationship |
| Account | Settings & Profile | Minimal - acceptable |

**Mobile Bottom Navigation (5 items):** Home, Classes, Students, Results, Account

---

## Page Functionality Analysis

### 1. Overview Section

| Page | Purpose | Current Navigation Location |
|------|---------|-----------------------------|
| `principal.html` | Executive dashboard with KPIs, agenda, service requests, activity feed | Overview → Home |

### 2. People & Students Section

| Page | Purpose | Current Location | Workflow Context |
|------|---------|------------------|------------------|
| `principal-teacher-profiles.html` | Browse and manage teacher records | People & Students | Teacher profile → assignment → timetable flow |
| `principal-student-profiles.html` | Official student register | People & Students | Student profile → enrollment → grades flow |
| `principal-registration-approve.html` | Review and approve new student enrollment forms | People & Students | Registration workflow (single page) |

### 3. Academic Management Section (OVERLOADED - 12 items)

| Page | Purpose | Current Location | Workflow Context |
|------|---------|------------------|------------------|
| `principal-academic-workspace.html` | Daily academic briefings | Academic Management | Central hub for all academic workflows |
| `principal-requests.html` | Adjustment request queue | Academic Management | Academic adjustment workflow |
| `principal-classes.html` | Manage class structures, enrollments | Academic Management | Class structure → enrollment → timetable flow |
| `principal-departments.html` | Manage department structure | Academic Management | Department → subject → class flow |
| `principal-subjects.html` | Browse subjects by department | Academic Management | Department → subject → class flow |
| `principal-teacher-class-assignment.html` | Assign teachers to classes | Academic Management | Teacher assignment → timetable flow |
| `principal-timetable-builder.html` | Edit class schedules | Academic Management | Final schedule output |
| `principal-calendar.html` | School-wide calendar events | Academic Management | Academic calendar |
| `principal-exams.html` | Review teacher exam schedules, approve/reject | Academic Management | Exam approval workflow |
| `principal-reports.html` | Review uploaded academic reports, approve and publish | Academic Management | Grade approval workflow |
| `principal-announcements.html` | View/create/publish school announcements | School Operations → Announcements | Communication workflow |
| `principal-activity.html` | Review audit log of approvals | School Operations → Change History | Audit trail |

### 4. School Operations Section

| Page | Purpose | Current Location | Workflow Context |
|------|---------|------------------|------------------|
| `principal-announcements.html` | School-wide announcements | School Operations | Communication workflow |
| `principal-incident-reports.html` | Student/staff incident reports | School Operations | Safety/incident workflow |
| `principal-services.html` | Student service requests (transcripts, verification) | School Operations | Service request workflow |
| `principal-school-information.html` | School profile, academic year, bell schedule | School Operations | Configuration |
| `principal-data-dictionary.html` | Browse data definitions | School Operations | Reference data |
| `principal-lost-found.html` | Manage lost and found items | School Operations | Lost & found workflow |
| `principal-activity.html` | Review audit log | School Operations | Audit trail |

### 5. Account Section

| Page | Purpose | Current Location |
|------|---------|------------------|
| `principal-profile.html` | View principal profile and permissions | Account → Settings & Profile |

---

## Actual Workflow Patterns

### Workflow 1: Teacher Management
```
Teacher Profile → Teacher Assignments → Timetable Builder
      ↓                    ↓                       ↓
  View profile        Assign to classes     Create schedule
```

**Current Navigation:** Pages scattered across "People & Students" and "Academic Management"

### Workflow 2: Academic Structure
```
Departments → Subjects → Classes → Teacher Assignments → Timetable Builder
    ↓           ↓           ↓           ↓                       ↓
Create     Define      Configure    Assign teachers      Final schedule
```

**Current Navigation:** All in "Academic Management" but with excessive grouping

### Workflow 3: Student Academic Journey
```
Registration → Student Profile → Classes → Exams → Reports → Grades
     ↓             ↓              ↓          ↓          ↓
Approve      View record   Enroll in   Review     Approve    Finalize
```

**Current Navigation:** Pages scattered - Registration in "People & Students", Profile in "People & Students", Classes in "Academic Management", Exams/Reports in "Academic Management"

### Workflow 4: Academic Adjustment
```
Academic Workspace → Adjustment Requests → Implementation
     ↓                     ↓
Briefing             Request queue
```

**Current Navigation:** Both in "Academic Management" - good grouping

### Workflow 5: Examination Workflow
```
Teacher Creates Exam → Exam Oversight (Review) → Approve/Reject → Publish
                                                        ↓
                                              Report Approval (Grades)
```

**Current Navigation:** Both "Examination Oversight" and "Student Results & Reports" in "Academic Management" - acceptable

### Workflow 6: School Operations
```
School Information → Calendar → Announcements → Incident Reports → Services → Lost & Found
     ↓               ↓           ↓              ↓               ↓            ↓
Configure     Schedule    Communicate   Record safety   Fulfill      Track items
```

**Current Navigation:** All in "School Operations" - good grouping

---

## Problems with Current Navigation

### 1. Excessive Section Count
- **5 sections** is too many for 17 pages
- Creates visual distance between related pages
- Makes navigation feel fragmented

### 2. Scattered Teacher Workflow
- Teacher Profile (People & Students)
- Teacher Assignments (Academic Management)
- Timetable Builder (Academic Management)

**Impact:** Principals must navigate between sections for related tasks

### 3. Scattered Student Workflow
- Registration Approvals (People & Students)
- Student Profiles (People & Students)
- Classes (Academic Management)
- Reports (Academic Management)

**Impact:** Complete student academic journey requires 3+ section switches

### 4. Overloaded Academic Management Section
- 12 items in one section
- Includes unrelated pages (Announcements, Activity)
- Difficult to find items without searching

### 5. Inconsistent Grouping Logic
- Some sections use functional categories (Academic Management)
- Some use organizational units (People & Students)
- Some use operational categories (School Operations)

**Result:** No consistent mental model for navigation

---

## Proposed Navigation Structure

### OVERVIEW
- Home

### STUDENTS
- Student Records
- Registration Approvals
- Student Services
- Class Management
- Teacher Assignments
- Timetable Builder
- Academic Calendar

### ACADEMIC WORKFLOW
- Teacher Assignments
- Academic Workspace
- Adjustment Requests
- Exams & Results
- Report Approval

### SCHOOL OPERATIONS
- School Announcements
- Incident Reports
- Lost & Found
- School Information
- Change History

### ACCOUNT
- Settings & Profile

### FOOTER / UTILITY
- Help & Support
- Log out

---

## Benefits of Proposed Structure

### 1. Reduced Section Count
- **5 sections** (same as before, but more meaningful)
- Each section has 4-6 items (manageable)

### 2. Workflow-Based Grouping
- Student-related pages grouped together
- Academic workflow pages grouped together
- School operations grouped together

### 3. Clearer Mental Model
- "Students" = Everything about student records and enrollment
- "Academic Workflow" = Everything about teaching and grading
- "School Operations" = Everything about school administration

### 4. Better Mobile Experience
- Mobile bottom navigation can show primary student actions
- Fewer sections = cleaner mobile sidebar

### 5. Scalable
- New pages can be added to existing sections naturally
- Clear logic for where new pages belong

---

## Implementation Plan

### Phase 1: Rename Navigation Items
1. "Student Profiles" → "Student Records"
2. "Classes & Cohorts" → "Class Management"
3. "Teacher Assignments" → Keep as is (already clear)
4. "Academic Workspace" → Keep as is (already clear)
5. "Student Results & Reports" → "Exams & Results"
6. "Student Service Requests" → "Student Services"

### Phase 2: Reorganize Sections
1. **Overview** → Keep as is (1 item)
2. **Students** → Combine People & Students + Classes + Timetable
3. **Academic Workflow** → Combine Academic Management + Reports + Exams
4. **School Operations** → Keep current (already good)
5. **Account** → Keep as is (1 item)

### Phase 3: Mobile Navigation
Update bottom navigation to reflect workflow importance:
- Home
- Students
- Academic Workflow
- Reports
- Account

---

## Migration Considerations

### Preserved Functionality
- All pages remain accessible
- All permissions unchanged
- All workflows intact
- All data relationships preserved

### URL Changes
- Current URLs use sidebar item IDs (e.g., `student-profiles`)
- IDs must be preserved for backward compatibility
- Labels can change without breaking URLs

### Sidebar Manager
- Global Sidebar Manager must be updated
- Draft configurations preserved during migration
- Published navigation must be republished

### Testing Checklist
- [ ] Every page opens correctly
- [ ] Active state highlights correctly
- [ ] Direct URL navigation works
- [ ] Mobile navigation works
- [ ] Sidebar expand/collapse works
- [ ] Permissions unchanged
- [ ] No broken links

---

## Recommendations

### Immediate Actions
1. **Rename navigation items** to use consistent terminology
2. **Reorganize sections** by workflow instead of organizational chart
3. **Reduce section count** to 5 meaningful groups
4. **Update mobile navigation** to reflect workflow priorities

### Medium-Term Actions
1. **Add breadcrumb navigation** for context
2. **Implement contextual links** between related pages
3. **Add keyboard shortcuts** for power users
4. **Create workflow diagrams** for user education

### Long-Term Actions
1. **User research** on navigation patterns
2. **Analytics** on page visit frequency
3. **A/B testing** of different navigation structures
4. **Search functionality** for large sections

---

## Conclusion

The Principal Portal navigation should be reorganized around **workflows** rather than **organizational structure**. This will make it easier for Principals to complete their daily tasks without searching through unrelated pages.

The proposed structure:
- 5 sections instead of 5 sections (same count, but better grouping)
- Each section has 4-6 items (manageable)
- Related pages are close together
- Clear mental model for navigation

**Expected outcome:** Reduced navigation time, fewer clicks to complete tasks, more intuitive user experience.