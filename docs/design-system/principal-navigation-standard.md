# Principal Portal Navigation Standard

**Version:** 1.0  
**Date:** 2026-12-23  
**Status:** Approved - Implement in layout.js

---

## Navigation Structure

The Principal Portal uses a **workflow-based navigation structure** with 5 main sections. Each section groups pages by related tasks and workflows.

### Navigation Hierarchy

```
Overview (1 item)
├── Home

Students (3 items)
├── Student Records
├── Registration Approvals
├── Class Management

Teachers (3 items)
├── Teacher Profiles
├── Teacher Assignments
├── Timetable Builder

Academic Workflow (7 items)
├── Academic Workspace
├── Adjustment Requests
├── Academic Departments
├── Curriculum Subjects
├── Academic Calendar
├── Exams & Results
└── Report Approval

School Operations (6 items)
├── School Announcements
├── Incident Reports
├── Student Services
├── School Information
├── Lost & Found
└── Change History

Account (1 item)
└── Settings & Profile
```

**Total:** 21 navigation items across 5 sections

---

## Section Details

### Overview Section

**Purpose:** Quick access to main dashboard

| ID | Label | Icon | Page | Order |
|----|-------|------|------|-------|
| dashboard | Home | home | principal.html | 1 |

### Students Section

**Purpose:** Everything about student records and enrollment

| ID | Label | Icon | Page | Order |
|----|-------|------|------|-------|
| student-profiles | Student Records | user | principal-student-profiles.html | 1 |
| registration-approve | Registration Approvals | personCheckFill | principal-registration-approve.html | 2 |
| classes | Class Management | classes | principal-classes.html | 3 |

### Teachers Section

**Purpose:** Teacher management workflow

| ID | Label | Icon | Page | Order |
|----|-------|------|------|-------|
| teacher-profiles | Teacher Profiles | teachers | principal-teacher-profiles.html | 1 |
| teacher-assignments | Teacher Assignments | swapHorizontal | principal-teacher-class-assignment.html | 2 |
| timetable-builder | Timetable Builder | timetable | principal-timetable-builder.html | 3 |

### Academic Workflow Section

**Purpose:** Academic operations and grade management

| ID | Label | Icon | Page | Order |
|----|-------|------|------|-------|
| academic-workspace | Academic Workspace | dashboard | principal-academic-workspace.html | 1 |
| adjustment-requests | Adjustment Requests | documents | principal-requests.html | 2 |
| departments | Academic Departments | departments | principal-departments.html | 3 |
| curriculum-subjects | Curriculum Subjects | book | principal-subjects.html | 4 |
| academic-calendar | Academic Calendar | calendar | principal-calendar.html | 5 |
| exams | Exams & Results | exams | principal-exams.html | 6 |
| reports | Report Approval | report | principal-reports.html | 7 |

### School Operations Section

**Purpose:** School administration and operations

| ID | Label | Icon | Page | Order |
|----|-------|------|------|-------|
| announcements | School Announcements | megaphone | announcements.html?portal=principal | 1 |
| incident-reports | Incident Reports | shieldExclamation | principal-incident-reports.html | 2 |
| service-requests | Student Services | grid | principal-services.html | 3 |
| school-information | School Information | bank | principal-school-information.html | 4 |
| lost-found | Lost & Found | lostFound | principal-lost-found.html | 5 |
| activity | Change History | clock | principal-activity.html | 6 |

### Account Section

**Purpose:** User profile and settings

| ID | Label | Icon | Page | Order |
|----|-------|------|------|-------|
| profile | Settings & Profile | settings | principal-profile.html | 1 |

---

## Mobile Bottom Navigation

**Purpose:** Primary access to key workflows on mobile devices

| ID | Label | Icon | Page | Order |
|----|-------|------|------|-------|
| home | Home | home | principal.html | 1 |
| students | Students | users | principal-student-profiles.html | 2 |
| teachers | Teachers | teachers | principal-teacher-profiles.html | 3 |
| reports | Reports | report | principal-reports.html | 4 |
| profile | Account | user | principal-profile.html | 5 |

---

## Navigation Configuration (layout.js)

### Desktop Sidebar

```javascript
principal: {
  brand: "Principal", 
  meta: "School Operations · 2025–26",
  groups: [
    { id: "overview", label: "Overview", icon: "dashboard", links: [
      { id: "dashboard", label: "Home", icon: "home", href: "pages/principal/principal.html" },
    ]},
    { id: "students", label: "Students", icon: "users", links: [
      { id: "student-profiles", label: "Student Records", icon: "user", href: "pages/principal/principal-student-profiles.html" },
      { id: "registration-approve", label: "Registration Approvals", icon: "personCheckFill", href: "pages/principal/principal-registration-approve.html" },
      { id: "classes", label: "Class Management", icon: "classes", href: "pages/principal/principal-classes.html" },
    ]},
    { id: "teacher-workflow", label: "Teachers", icon: "teachers", links: [
      { id: "teacher-profiles", label: "Teacher Profiles", icon: "teachers", href: "pages/principal/principal-teacher-profiles.html" },
      { id: "teacher-assignments", label: "Teacher Assignments", icon: "swapHorizontal", href: "pages/principal/principal-teacher-class-assignment.html" },
      { id: "timetable-builder", label: "Timetable Builder", icon: "timetable", href: "pages/principal/principal-timetable-builder.html" },
    ]},
    { id: "academic-workflow", label: "Academic Workflow", icon: "school", links: [
      { id: "academic-workspace", label: "Academic Workspace", icon: "dashboard", href: "pages/principal/principal-academic-workspace.html" },
      { id: "adjustment-requests", label: "Adjustment Requests", icon: "documents", href: "pages/principal/principal-requests.html" },
      { id: "departments", label: "Academic Departments", icon: "departments", href: "pages/principal/principal-departments.html" },
      { id: "curriculum-subjects", label: "Curriculum Subjects", icon: "book", href: "pages/principal/principal-subjects.html" },
      { id: "academic-calendar", label: "Academic Calendar", icon: "calendar", href: "pages/principal/principal-calendar.html" },
      { id: "exams", label: "Exams & Results", icon: "exams", href: "pages/principal/principal-exams.html" },
      { id: "reports", label: "Report Approval", icon: "report", href: "pages/principal/principal-reports.html" },
    ]},
    { id: "school-operations", label: "School Operations", icon: "grid", links: [
      { id: "announcements", label: "School Announcements", icon: "megaphone", href: "pages/shared/announcements.html?portal=principal" },
      { id: "incident-reports", label: "Incident Reports", icon: "shieldExclamation", href: "pages/principal/principal-incident-reports.html" },
      { id: "service-requests", label: "Student Services", icon: "grid", href: "pages/principal/principal-services.html" },
      { id: "school-information", label: "School Information", icon: "bank", href: "pages/principal/principal-school-information.html" },
      { id: "lost-found", label: "Lost & Found", icon: "lostFound", href: "pages/principal/principal-lost-found.html" },
      { id: "activity", label: "Change History", icon: "clock", href: "pages/principal/principal-activity.html" },
    ]},
    { id: "account", label: "Account", icon: "user", links: [
      { id: "profile", label: "Settings & Profile", icon: "settings", href: "pages/principal/principal-profile.html" },
    ]},
  ],
}
```

### Mobile Bottom Navigation

```javascript
principal: [
  { id:"home",       label:"Home",       icon:"home",           href:"pages/principal/principal.html" },
  { id:"students",   label:"Students",   icon:"users",          href:"pages/principal/principal-student-profiles.html" },
  { id:"teachers",   label:"Teachers",   icon:"teachers",       href:"pages/principal/principal-teacher-profiles.html" },
  { id:"reports",    label:"Reports",    icon:"report",         href:"pages/principal/principal-reports.html" },
  { id:"profile",    label:"Account",    icon:"user",           href:"pages/principal/principal-profile.html" },
],
```

---

## Workflow-Based Grouping Logic

### Students Workflow
```
Registration → Student Records → Class Management
```

**Pages:** Registration Approvals, Student Records, Class Management

**Rationale:** All related to student enrollment and class assignment

### Teachers Workflow
```
Teacher Profile → Teacher Assignments → Timetable Builder
```

**Pages:** Teacher Profiles, Teacher Assignments, Timetable Builder

**Rationale:** Teacher management is a complete workflow from hiring to scheduling

### Academic Workflow
```
Academic Workspace → Adjustment Requests → Departments → Subjects → Calendar → Exams → Reports
```

**Pages:** Academic Workspace, Adjustment Requests, Departments, Subjects, Calendar, Exams, Reports

**Rationale:** All related to academic operations and grade management

### School Operations Workflow
```
School Information → Announcements → Incidents → Services → Lost & Found → History
```

**Pages:** School Information, School Announcements, Incident Reports, Student Services, Lost & Found, Change History

**Rationale:** All related to school administration and operations

---

## Design Rules

### Sidebar Styling

- **Section headings:** 500 weight, 14px, uppercase with separator
- **Navigation items:** 44px height, 16px padding, 14px text
- **Active state:** Green background (#176B45), white text, right border
- **Hover state:** Subtle gray highlight
- **Icons:** 24px thin outlined SVGs via NGIS.icon()

### Mobile Navigation

- **Bottom navigation bar:** 64px height
- **Active state:** Green accent color
- **Labels:** Max 10 characters for clarity
- **Icons:** 24px thin outlined SVGs

### Keyboard Navigation

- **Tab order:** Follow visual order
- **Focus indicator:** 2px green outline
- **Expand/collapse:** Enter key or arrow keys

---

## Access Permissions

**Principal Portal Access:**
- Role: `principal`, `admin`, `super_admin`
- Campus restrictions: Configurable per principal
- Department restrictions: Configurable per principal

**No permission changes** are made during navigation redesign. All existing permission checks remain unchanged.

---

## Testing Checklist

- [ ] Desktop sidebar opens and closes correctly
- [ ] Mobile hamburger menu opens sidebar
- [ ] Mobile bottom navigation works
- [ ] Active state highlights correctly
- [ ] Direct URL navigation works
- [ ] All pages load without errors
- [ ] Mobile sidebar collapses correctly
- [ ] No horizontal overflow on mobile
- [ ] Labels fit within sidebar width
- [ ] Icons render correctly
- [ ] Keyboard navigation works

---

## Migration Notes

### Backward Compatibility

- All page IDs preserved (sidebar IDs match href patterns)
- URLs unchanged (pages still at same paths)
- Mobile bottom navigation IDs updated but routes preserved

### Sidebar Manager

- Global Sidebar Manager (admin-dashboard-content.html) must be updated
- Published navigation must be republished after code changes

### User Communication

- No user action required
- Navigation changes are automatic on next page load
- No bookmarks or direct URLs broken

---

## Future Development

### Add New Pages

When adding new pages to Principal Portal:

1. Determine workflow category
2. Choose appropriate section
3. Assign unique ID matching href pattern
4. Add to layout.js configuration
5. Add icon reference in NGIS.icon() engine
6. Test in all responsive breakpoints

### Remove Pages

When removing pages:

1. Remove from layout.js configuration
2. Remove from Global Sidebar Manager
3. Update any related documentation
4. Test navigation works without page

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-23 | Initial approved navigation structure |

---

## References

- `docs/audit/principal-portal-information-architecture.md` - Full audit documentation
- `assets/js/layout.js` - Navigation configuration source
- `AGENTS.md` - Global design standards
- `docs/TABLE-DESIGN-SYSTEM.md` - Table design standards
- `docs/TEACHER-PORTAL-DESIGN-SYSTEM.md` - Teacher portal design standards