# Script to update student-profile.html and profile-v2.css

html_path = 'pages/student/student-profile.html'
with open(html_path, 'r', encoding='utf-8') as f:
    html = f.read()

# Replace structure between <main class="main"> and <!-- ═══════════ Profile Picture Crop
start_marker = '<main class="main">\n<header id="heroBanner" role="banner"></header>'
end_marker = '<!-- ═══════════ Profile Picture Crop & Preview Modal ═══════════ -->'

idx_start = html.find(start_marker)
idx_end = html.find(end_marker)

if idx_start == -1 or idx_end == -1:
    print('Markers not found! start:', idx_start, 'end:', idx_end)
    exit(1)

new_middle = '''<main class="main">
<header id="heroBanner" role="banner"></header>

<!-- Unified Subpage Overlap Container (matching NGIS Student Portal shared layout standard) -->
<div class="subpage-container pf2-page" id="profileContent">
  <div class="pf2-overlap">

    <!-- ═══════════ Unified 2-Column Deck: Profile Sidebar & Main Information Panel Aligned at Top ═══════════ -->
    <div class="pf2-grid">

      <!-- ═══════════ LEFT: Identity Dossier & Academic Info ═══════════ -->
      <aside class="pf2-left">

        <section class="pf2-card pf2-identity" aria-labelledby="pf2Name">
          <div class="pf2-identity-strip"></div>
          <div class="pf2-avatar-wrap">
            <img class="pf2-avatar" id="pf2Avatar" src="../../assets/images/dashboard-student-portrait.jpg" alt="Student profile photo">
            <button class="pf2-avatar-edit" id="pf2EditAvatarBtn" type="button" aria-label="Update profile photo" title="Change profile picture">
              <span data-ngis-icon="edit"></span>
            </button>
            <input type="file" id="pf2AvatarInput" accept="image/jpeg,image/png,image/webp" style="display:none;" aria-label="Upload profile photo">
          </div>
          <h2 class="pf2-name" id="pf2Name">Nrinphouneta Hok</h2>
          <p class="pf2-grade" id="pf2Grade">Grade 11 · Section A (High School)</p>
          <span class="pf2-pill">Active Enrolled</span>

          <div class="pf2-divider"></div>

          <ul class="pf2-details">
            <li>
              <span class="pf2-detail-ico"><span data-ngis-icon="award"></span></span>
              <span class="pf2-detail-body">
                <span class="pf2-detail-lbl">Student ID</span>
                <span class="pf2-detail-val" id="pf2StudentId">NGIS-2026-104</span>
              </span>
            </li>
            <li>
              <span class="pf2-detail-ico"><span data-ngis-icon="mail"></span></span>
              <span class="pf2-detail-body">
                <span class="pf2-detail-lbl">Institutional Email</span>
                <span class="pf2-detail-val pf2-truncate" id="pf2Email">nrinphouneta@ngis.edu.kh</span>
              </span>
            </li>
            <li>
              <span class="pf2-detail-ico"><span data-ngis-icon="calendar"></span></span>
              <span class="pf2-detail-body">
                <span class="pf2-detail-lbl">Enrolled Term</span>
                <span class="pf2-detail-val">September 2024 · Cohort 11</span>
              </span>
            </li>
            <li>
              <span class="pf2-detail-ico"><span data-ngis-icon="mapPin"></span></span>
              <span class="pf2-detail-body">
                <span class="pf2-detail-lbl">Campus</span>
                <span class="pf2-detail-val">Tuol Kork Main Campus</span>
              </span>
            </li>
          </ul>
        </section>

        <section class="pf2-card pf2-advisor" aria-label="Academic advisor">
          <div class="pf2-advisor-avatar">SJ</div>
          <div class="pf2-advisor-body">
            <span class="pf2-detail-lbl">Academic Advisor</span>
            <span class="pf2-advisor-name">Dr. Sarah Jenkins</span>
            <span class="pf2-advisor-dept">Dept. of STEM &amp; Guidance</span>
          </div>
          <button class="pf2-btn pf2-btn-soft" type="button" onclick="pf2Toast('Message composed to your academic advisor', 'info')">Contact</button>
        </section>

        <section class="pf2-card pf2-achievements" aria-label="Achievements">
          <h3 class="pf2-card-kicker" style="display:flex;align-items:center;gap:6px;"><img src="../../assets/images/icons-3d/trophy.png" width="18" height="18" class="ngis-3d-icon" alt="">Achievements</h3>
          <div class="pf2-badges">
            <div class="pf2-badge"><img src="../../assets/images/icons-3d/trophy.png" width="20" height="20" class="ngis-3d-icon" alt="Honor Roll"><span>Honor Roll</span></div>
            <div class="pf2-badge"><img src="../../assets/images/icons-3d/ok.png" width="20" height="20" class="ngis-3d-icon" alt="Perfect Attendance"><span>Perfect Attendance</span></div>
            <div class="pf2-badge"><img src="../../assets/images/icons-3d/calculator.png" width="20" height="20" class="ngis-3d-icon" alt="Math Olympiad"><span>Math Olympiad</span></div>
          </div>
        </section>

      </aside>

      <!-- ═══════════ RIGHT: Main Information Card with Integrated Segmented Tab Control ═══════════ -->
      <section class="pf2-right pf2-card pf2-main-card">

        <!-- Main Card Header: Tabs on Left, Active Status Badge on Right -->
        <div class="pf2-main-head">
          <div class="pf2-tabs" role="tablist" aria-label="Profile sections">
            <button class="pf2-tab active" type="button" id="pf2TabPersonal" role="tab" aria-selected="true" aria-controls="pf2PanePersonal" onclick="pf2SwitchTab('personal')">
              <span data-ngis-icon="user"></span> Personal Information
            </button>
            <button class="pf2-tab" type="button" id="pf2TabAcademic" role="tab" aria-selected="false" aria-controls="pf2PaneAcademic" onclick="pf2SwitchTab('academic')">
              <span data-ngis-icon="grades"></span> Academic Summary
            </button>
            <button class="pf2-tab" type="button" id="pf2TabActivity" role="tab" aria-selected="false" aria-controls="pf2PaneActivity" onclick="pf2SwitchTab('activity')">
              <span data-ngis-icon="calendar"></span> Activity Logs
            </button>
          </div>

          <div class="pf2-status-pill">
            <span class="pf2-status-dot"></span>
            <span>Active Student</span>
            <span class="pf2-status-sep">·</span>
            <span>2025–26</span>
          </div>
        </div>

        <!-- Main Card Body: hosting Tab Panes -->
        <div class="pf2-main-body">

          <!-- Pane 1: Personal information -->
          <div class="pf2-pane" id="pf2PanePersonal" role="tabpanel" aria-labelledby="pf2TabPersonal">
            <div class="pf2-pane-inner">
              <div class="pf2-form-head">
                <div>
                  <h3 class="pf2-form-title">Personal Information</h3>
                  <p class="pf2-form-sub">Official registry records for student identification and family communication.</p>
                </div>
                <span class="pf2-verified">Last verified: 12 Oct 2026</span>
              </div>
              <form class="pf2-form" id="pf2PersonalForm">
                <div class="pf2-form-grid">
                  <div class="pf2-field">
                    <label class="pf2-label" for="pf2First">First Name</label>
                    <input class="pf2-input" id="pf2First" type="text" value="Nrinphouneta">
                  </div>
                  <div class="pf2-field">
                    <label class="pf2-label" for="pf2Last">Last Name</label>
                    <input class="pf2-input" id="pf2Last" type="text" value="Hok">
                  </div>
                  <div class="pf2-field">
                    <label class="pf2-label" for="pf2Dob">Date of Birth</label>
                    <input class="pf2-input" id="pf2Dob" type="date" value="2009-03-14">
                  </div>
                  <div class="pf2-field">
                    <label class="pf2-label" for="pf2Gender">Gender</label>
                    <select class="pf2-input" id="pf2Gender">
                      <option value="Male" selected>Male</option>
                      <option value="Female">Female</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>
                  <div class="pf2-field">
                    <label class="pf2-label" for="pf2Phone">Phone Number (Personal / Emergency)</label>
                    <input class="pf2-input" id="pf2Phone" type="tel" value="+855 12 345 678">
                  </div>
                  <div class="pf2-field">
                    <label class="pf2-label" for="pf2AltEmail">Official Student Email</label>
                    <div class="pf2-input-wrap">
                      <input class="pf2-input pf2-input-readonly" id="pf2AltEmail" type="email" value="nrinphouneta@ngis.edu.kh" readonly>
                      <span class="pf2-inline-tag">Verified</span>
                    </div>
                  </div>
                  <div class="pf2-field pf2-field-wide">
                    <label class="pf2-label" for="pf2Address">Residential Home Address</label>
                    <input class="pf2-input" id="pf2Address" type="text" value="St. 210, Sangkat Tuol Svay Prey, Phnom Penh">
                  </div>
                </div>
                <div class="pf2-form-foot">
                  <p>Some field updates require registrar or parental authorization.</p>
                  <button class="pf2-btn pf2-btn-primary" type="submit"><span data-ngis-icon="check"></span> Save Changes</button>
                </div>
              </form>
            </div>
          </div>

          <!-- Pane 2: Academic summary -->
          <div class="pf2-pane" id="pf2PaneAcademic" role="tabpanel" aria-labelledby="pf2TabAcademic" hidden>
            <div class="pf2-pane-inner">
              <div class="pf2-form-head">
                <div>
                  <h3 class="pf2-form-title">Academic Summary</h3>
                  <p class="pf2-form-sub">Current semester statistics, enrollment, and cumulative attendance.</p>
                </div>
              </div>
              <div class="pf2-metrics">
                <div class="pf2-metric">
                  <span class="pf2-metric-label">Attendance Rate</span>
                  <div class="pf2-metric-line">
                    <span class="pf2-metric-value pf2-good">94%</span>
                    <div class="pf2-ring" style="--pct:94;"></div>
                  </div>
                  <span class="pf2-metric-note">Excellent · above 90% threshold</span>
                </div>
                <div class="pf2-metric">
                  <span class="pf2-metric-label">Enrolled Subjects</span>
                  <div class="pf2-metric-line">
                    <span class="pf2-metric-value">29</span>
                    <span class="pf2-metric-hint">34 total credits</span>
                  </div>
                  <span class="pf2-metric-note">8 core · 3 AP · 4 electives</span>
                </div>
                <div class="pf2-metric">
                  <span class="pf2-metric-label">Archived Report Cards</span>
                  <div class="pf2-metric-line">
                    <span class="pf2-metric-value">3</span>
                    <span class="pf2-metric-hint pf2-good">All passed</span>
                  </div>
                  <a class="pf2-link" href="student-grades.html"><span data-ngis-icon="download"></span> Download Official Transcript</a>
                </div>
                <div class="pf2-metric">
                  <span class="pf2-metric-label">Active Coursework</span>
                  <div class="pf2-metric-line"><span class="pf2-metric-value">4</span><span class="pf2-metric-hint pf2-warn">Due this week</span></div>
                  <span class="pf2-metric-note">Physics Lab · Lit Essay · Calculus HW</span>
                </div>
              </div>
              <div class="pf2-track">
                <div class="pf2-track-ico">AP</div>
                <div class="pf2-track-body">
                  <h4>Advanced Placement (AP) Diploma Track</h4>
                  <p>On schedule for honors graduation in June 2027.</p>
                </div>
                <a class="pf2-link" href="student-grades.html">View Track <span data-ngis-icon="chevronRight"></span></a>
              </div>
            </div>
          </div>

          <!-- Pane 3: Activity logs -->
          <div class="pf2-pane" id="pf2PaneActivity" role="tabpanel" aria-labelledby="pf2TabActivity" hidden>
            <div class="pf2-pane-inner">
              <div class="pf2-form-head pf2-activity-head">
                <div>
                  <h3 class="pf2-form-title">Activity Logs</h3>
                  <p class="pf2-form-sub">Chronological audit trail of your authenticated student sessions, coursework submissions, and profile updates.</p>
                </div>
                <div class="pf2-activity-filters">
                  <div class="pf2-filter-group">
                    <label for="pf2ActivityDate" class="sr-only">Filter by date</label>
                    <input type="date" id="pf2ActivityDate" class="pf2-input pf2-input-sm" aria-label="Filter activities by date">
                    <select id="pf2ActivityCategory" class="pf2-input pf2-input-sm" aria-label="Filter activities by category">
                      <option value="all">All Events</option>
                      <option value="profile">Profile &amp; Identity</option>
                      <option value="academic">Academic &amp; Coursework</option>
                      <option value="auth">Account Access</option>
                      <option value="service">Student Services</option>
                    </select>
                    <button type="button" class="pf2-btn pf2-btn-soft pf2-btn-sm" id="pf2ActivityRefresh" title="Refresh activities">
                      <span data-ngis-icon="search"></span>
                    </button>
                  </div>
                </div>
              </div>

              <!-- Timeline Container -->
              <div class="pf2-timeline-wrap">
                <div class="pf2-timeline" id="pf2ActivityTimeline">
                  <!-- Dynamically populated by profile-v2.js -->
                </div>

                <!-- Empty State -->
                <div class="pf2-empty-state" id="pf2ActivityEmpty" style="display:none;">
                  <div class="pf2-empty-icon"><span data-ngis-icon="info"></span></div>
                  <h4 class="pf2-empty-title">No Activity Logs Found</h4>
                  <p class="pf2-empty-desc">No events match your selected date or filter criteria. Check back later or clear filters.</p>
                  <button type="button" class="pf2-btn pf2-btn-soft pf2-btn-sm" id="pf2ActivityResetFilters">Reset Filters</button>
                </div>

                <!-- Load More -->
                <div class="pf2-load-more-wrap" id="pf2ActivityLoadMoreWrap">
                  <button type="button" class="pf2-btn pf2-btn-soft" id="pf2ActivityLoadMore">
                    <span data-ngis-icon="chevronDown"></span> Load More Activities
                  </button>
                </div>
              </div>
            </div>
          </div>

        </div>
      </section>

    </div>
  </div>
</div>

'''

new_html = html[:idx_start] + new_middle + html[idx_end:]
with open(html_path, 'w', encoding='utf-8') as f:
    f.write(new_html)

print('Updated student-profile.html successfully!')
