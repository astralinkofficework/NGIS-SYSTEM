with open(r'assets/js/motion.js', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update pressFeedback
old_press = '''  function pressFeedback(el) {
    if (!el || prefersReducedMotion()) return;
    if (el.disabled || el.getAttribute("aria-disabled") === "true") return;'''

new_press = '''  function pressFeedback(el) {
    if (!el || prefersReducedMotion() || el.matches(".dept-card, .no-motion, [data-motion='false']")) return;
    if (el.disabled || el.getAttribute("aria-disabled") === "true") return;'''

# 2. Update releaseFeedback
old_rel = '''  function releaseFeedback(el) {
    if (!el || prefersReducedMotion()) return;'''

new_rel = '''  function releaseFeedback(el) {
    if (!el || prefersReducedMotion() || el.matches(".dept-card, .no-motion, [data-motion='false']")) return;'''

# 3. Update cardHoverEnter
old_enter = '''  function cardHoverEnter(card) {
    if (!card || prefersReducedMotion()) return;'''

new_enter = '''  function cardHoverEnter(card) {
    if (!card || prefersReducedMotion() || card.matches(".dept-card, .no-motion, [data-motion='false']")) return;'''

# 4. Update cardHoverLeave
old_leave = '''  function cardHoverLeave(card) {
    if (!card || prefersReducedMotion()) return;'''

new_leave = '''  function cardHoverLeave(card) {
    if (!card || prefersReducedMotion() || card.matches(".dept-card, .no-motion, [data-motion='false']")) return;'''

assert old_press in c, "old_press not found"
assert old_rel in c, "old_rel not found"
assert old_enter in c, "old_enter not found"
assert old_leave in c, "old_leave not found"

c = c.replace(old_press, new_press, 1)
c = c.replace(old_rel, new_rel, 1)
c = c.replace(old_enter, new_enter, 1)
c = c.replace(old_leave, new_leave, 1)

# Remove ".dept-card" from selectors
c = c.replace('      ".dept-card",\n', '')

with open(r'assets/js/motion.js', 'w', encoding='utf-8') as f:
    f.write(c)

print("SUCCESS: Updated assets/js/motion.js")
