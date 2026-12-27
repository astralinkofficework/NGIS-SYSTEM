---
name: Academic Clarity
colors:
  surface: '#f6fafc'
  surface-dim: '#d6dbdc'
  surface-bright: '#f6fafc'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f0f4f6'
  surface-container: '#eaeef0'
  surface-container-high: '#e5e9eb'
  surface-container-highest: '#dfe3e5'
  on-surface: '#171c1e'
  on-surface-variant: '#3e494c'
  inverse-surface: '#2c3133'
  inverse-on-surface: '#edf1f3'
  outline: '#6e797c'
  outline-variant: '#bdc8cc'
  surface-tint: '#00687a'
  primary: '#006577'
  on-primary: '#ffffff'
  primary-container: '#008096'
  on-primary-container: '#f9fdff'
  inverse-primary: '#6dd4ee'
  secondary: '#306670'
  on-secondary: '#ffffff'
  secondary-container: '#b3e9f5'
  on-secondary-container: '#356a75'
  tertiary: '#8a4d04'
  on-tertiary: '#ffffff'
  tertiary-container: '#a8641f'
  on-tertiary-container: '#fffbff'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#abedff'
  primary-fixed-dim: '#6dd4ee'
  on-primary-fixed: '#001f26'
  on-primary-fixed-variant: '#004e5c'
  secondary-fixed: '#b6ebf8'
  secondary-fixed-dim: '#9acfdb'
  on-secondary-fixed: '#001f25'
  on-secondary-fixed-variant: '#134e58'
  tertiary-fixed: '#ffdcc1'
  tertiary-fixed-dim: '#ffb779'
  on-tertiary-fixed: '#2e1500'
  on-tertiary-fixed-variant: '#6c3a00'
  background: '#f6fafc'
  on-background: '#171c1e'
  surface-variant: '#dfe3e5'
typography:
  display-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 60px
    letterSpacing: -0.02em
  display-lg-mobile:
    fontFamily: Plus Jakarta Sans
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  title-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  label-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.05em
  status-badge:
    fontFamily: Plus Jakarta Sans
    fontSize: 13px
    fontWeight: '600'
    lineHeight: 18px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  container-max: 1280px
  gutter: 24px
  margin-desktop: 40px
  margin-mobile: 20px
  stack-sm: 8px
  stack-md: 16px
  stack-lg: 32px
  section-gap: 64px
---

## Brand & Style

This design system is engineered for a premium Student Portal experience, prioritizing focus, cognitive ease, and academic confidence. The brand personality is professional yet encouraging—moving away from traditional "institutional" aesthetics toward a modern, high-end educational tool.

The visual style follows a **refined minimalism** approach with elements of **Glassmorphism**. It utilizes expansive white space to reduce "dashboard fatigue," allowing students to focus on their coursework without visual clutter. The interface feels light and airy, using subtle depth to distinguish between the canvas and interactive learning modules. High-quality typography and a precise grid system ensure the platform feels like an enterprise-grade productivity suite specifically tailored for the next generation of learners.

## Colors

The palette is anchored by a sophisticated range of teals and cyans, providing a sense of calm and intellectual focus. 

- **Primary & Secondary:** Used for core navigational elements and active states.
- **Surface:** The background remains a cool `#F8FAFC`, while cards and interactive surfaces use pure white to create a layered "stacking" effect.
- **Functional Colors:** Success, Warning, and Danger colors are used sparingly for feedback and grade indicators.
- **Subject-Coded Badges:** A dedicated palette for school subjects ensures students can quickly scan their schedule or gradebook. These should be used as background tints (10-15% opacity) with high-contrast text for accessibility.

## Typography

This design system uses **Plus Jakarta Sans** across all levels to maintain a friendly yet geometric and modern feel. 

- **Headlines:** Use tight letter-spacing and bold weights to establish a clear hierarchy for course names and module titles.
- **Body Copy:** Standardized at 16px for optimal legibility during long reading sessions or assignment descriptions.
- **Labels:** Small, uppercase labels are used for metadata like "Due Date" or "Credit Hours" to provide structure without competing with primary content.
- **Mobile Scaling:** Display sizes drop significantly on mobile to ensure header content remains visible above the fold.

## Layout & Spacing

The layout utilizes a **12-column fluid grid** for desktop and a **single-column vertical stack** for mobile. 

- **Whitespace:** Emphasized through large `section-gap` values to separate different academic categories (e.g., Today's Schedule vs. Upcoming Deadlines).
- **Safe Areas:** A 40px outer margin on desktop provides a "premium" framed look, centering the student's focus on the content cards.
- **Rhythm:** An 8px base unit drives all spacing decisions, ensuring a consistent vertical rhythm across different dashboard widgets.

## Elevation & Depth

Visual hierarchy is achieved through **Tonal Layering** and **Ambient Shadows**.

- **Level 0 (Canvas):** The `#F8FAFC` background.
- **Level 1 (Cards):** Pure white surfaces with a very soft, diffused shadow (`0 4px 20px rgba(25, 149, 173, 0.05)`). This creates a subtle lift without the harshness of traditional shadows.
- **Level 2 (Interactive/Hover):** When a student hovers over a course card, the shadow becomes more pronounced, and the card scales slightly (1.02x) to provide tactile feedback.
- **Overlays:** Modals and dropdowns use a background blur (12px) to maintain context of the underlying dashboard while focusing the user on the task at hand.

## Shapes

The design system uses a generous **roundedness** to evoke a friendly, approachable atmosphere suitable for students.

- **Main Cards:** Standardized at 20px to 24px radius to create a soft, modern container.
- **Buttons:** A medium radius of 12px distinguishes interactive elements from the containers they sit in.
- **Badges:** Use a smaller 8px radius to maintain a distinct "pill-like" look for status and subject tagging.

## Components

### Buttons & Inputs
- **Primary Button:** Solid `#1995AD` with white text. High-contrast, 12px rounded corners.
- **Input Fields:** Soft grey borders with a subtle teal glow on focus. Large internal padding for a "touch-friendly" feel.

### Status Badges
Status badges use a light background tint of their respective status color with high-contrast text:
- **Draft:** Grey-scale.
- **In Progress:** Light Blue/Teal tint.
- **Submitted:** Success Green tint.
- **Late:** Warning Orange tint.
- **Missing:** Danger Red tint.
- **Graded:** Primary Teal tint with a subtle border.

### Cards
- **Course Card:** Includes a subject-coded top border (4px), the course title, teacher name, and a "percentage complete" progress bar using a smooth, rounded track.
- **Assignment List Item:** A flat list item with a soft divider, featuring the status badge on the right and the due date in a subtle `body-sm` style.

### Subject Badges
- Used in the calendar and schedule view. These are small, high-density badges that use the subject-specific colors defined in the palette to provide instant visual categorization.