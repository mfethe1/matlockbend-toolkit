# Accessibility Guide

Ensuring JiraFlow is usable by everyone, including people with disabilities.

## Table of Contents

- [Standards](#standards)
- [Keyboard Navigation](#keyboard-navigation)
- [Screen Reader Support](#screen-reader-support)
- [Visual Accessibility](#visual-accessibility)
- [Motion & Animation](#motion--animation)
- [Forms](#forms)
- [Testing](#testing)
- [Component Patterns](#component-patterns)

---

## Standards

### WCAG 2.1 Compliance

We target **WCAG 2.1 Level AA** compliance:

| Principle | Description |
|-----------|-------------|
| **Perceivable** | Information must be presentable in ways users can perceive |
| **Operable** | Interface components must be operable by all users |
| **Understandable** | Information and UI operation must be understandable |
| **Robust** | Content must be robust enough for assistive technologies |

### Key Requirements

- Color contrast ratio of 4.5:1 for normal text
- Color contrast ratio of 3:1 for large text and UI components
- All functionality available via keyboard
- No content flashes more than 3 times per second
- Provide text alternatives for non-text content

---

## Keyboard Navigation

### Global Shortcuts

| Shortcut | Action |
|----------|--------|
| `Tab` | Move to next focusable element |
| `Shift + Tab` | Move to previous focusable element |
| `Enter` / `Space` | Activate focused button/link |
| `Escape` | Close modal/dropdown |
| `Arrow keys` | Navigate within components |

### Application Shortcuts

| Shortcut | Action |
|----------|--------|
| `?` | Open keyboard shortcuts help |
| `g` then `d` | Go to Dashboard |
| `g` then `b` | Go to Billing |
| `g` then `s` | Go to Settings |
| `/` | Focus search |
| `c` | Create new ticket |

### Implementation

```typescript
// hooks/use-keyboard-shortcuts.ts
import { useEffect } from 'react';

export function useKeyboardShortcuts() {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Don't trigger in input fields
      if (e.target instanceof HTMLInputElement ||
          e.target instanceof HTMLTextAreaElement) {
        return;
      }

      // ? for help
      if (e.key === '?' && !e.ctrlKey && !e.metaKey) {
        openShortcutsDialog();
      }

      // / for search
      if (e.key === '/' && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        focusSearch();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, []);
}
```

### Focus Management

```tsx
// Focus trap for modals
import { FocusTrap } from '@radix-ui/react-focus-trap';

function Modal({ children, open }) {
  return (
    <Dialog open={open}>
      <FocusTrap>
        <DialogContent>
          {children}
        </DialogContent>
      </FocusTrap>
    </Dialog>
  );
}

// Return focus after modal closes
function ModalTrigger() {
  const triggerRef = useRef<HTMLButtonElement>(null);

  return (
    <>
      <Button ref={triggerRef} onClick={openModal}>
        Open
      </Button>
      <Modal onClose={() => triggerRef.current?.focus()} />
    </>
  );
}
```

### Skip Links

```tsx
// components/layout/skip-link.tsx
export function SkipLink() {
  return (
    <a
      href="#main-content"
      className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-primary focus:text-primary-foreground focus:rounded"
    >
      Skip to main content
    </a>
  );
}

// In layout
<body>
  <SkipLink />
  <Header />
  <main id="main-content" tabIndex={-1}>
    {children}
  </main>
</body>
```

---

## Screen Reader Support

### Semantic HTML

```tsx
// Use semantic elements
<header>...</header>
<nav aria-label="Main navigation">...</nav>
<main>...</main>
<aside aria-label="Sidebar">...</aside>
<footer>...</footer>

// Use heading hierarchy
<h1>Page Title</h1>
<h2>Section</h2>
<h3>Subsection</h3>
```

### ARIA Labels

```tsx
// Provide accessible names for icon buttons
<Button aria-label="Close dialog">
  <XIcon aria-hidden="true" />
</Button>

// Describe complex widgets
<div
  role="tablist"
  aria-label="Account settings tabs"
>
  <button role="tab" aria-selected="true">Profile</button>
  <button role="tab" aria-selected="false">Security</button>
</div>

// Link icons to their controls
<label id="email-label">Email</label>
<input aria-labelledby="email-label" />
<p id="email-error" role="alert">Invalid email</p>
<input aria-describedby="email-error" aria-invalid="true" />
```

### Live Regions

```tsx
// Announce dynamic content
<div role="status" aria-live="polite">
  {successMessage}
</div>

<div role="alert" aria-live="assertive">
  {errorMessage}
</div>

// Toast notifications
function Toast({ message }) {
  return (
    <div role="status" aria-live="polite" aria-atomic="true">
      {message}
    </div>
  );
}
```

### Hiding Decorative Content

```tsx
// Hide decorative images
<img src="decoration.svg" alt="" aria-hidden="true" />

// Hide icons with text labels
<Button>
  <PlusIcon aria-hidden="true" />
  <span>Add Item</span>
</Button>

// Visually hidden but screen reader accessible
<span className="sr-only">Current step: 2 of 4</span>
```

---

## Visual Accessibility

### Color Contrast

```css
/* Minimum contrast ratios */
:root {
  /* 4.5:1 for normal text */
  --foreground: hsl(222.2 84% 4.9%);
  --background: hsl(0 0% 100%);

  /* 3:1 for large text (18px+ bold or 24px+) */
  --muted-foreground: hsl(215.4 16.3% 46.9%);

  /* 3:1 for UI components */
  --border: hsl(214.3 31.8% 91.4%);
}
```

### Don't Rely on Color Alone

```tsx
// Bad - color only indicates state
<div className={error ? 'text-red-500' : 'text-green-500'}>
  {message}
</div>

// Good - icon + color + text
<div className={error ? 'text-red-500' : 'text-green-500'}>
  {error ? <XCircle aria-hidden="true" /> : <CheckCircle aria-hidden="true" />}
  <span>{error ? 'Error: ' : 'Success: '}{message}</span>
</div>
```

### Focus Indicators

```css
/* Visible focus styles */
:focus-visible {
  outline: 2px solid hsl(var(--ring));
  outline-offset: 2px;
}

/* Don't remove focus styles */
/* BAD: :focus { outline: none; } */
```

### Text Sizing

```css
/* Use relative units */
font-size: 1rem;      /* Good */
font-size: 16px;      /* Avoid - doesn't scale */

/* Ensure text scales to 200% */
html {
  font-size: 100%; /* Respects user preferences */
}
```

### Touch Targets

```tsx
// Minimum 44x44px touch targets
<Button className="min-h-[44px] min-w-[44px] p-3">
  <MenuIcon />
</Button>

// Adequate spacing between targets
<nav className="flex gap-4">
  <NavLink>Home</NavLink>
  <NavLink>About</NavLink>
</nav>
```

---

## Motion & Animation

### Respecting User Preferences

```css
/* Reduce motion when requested */
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

```tsx
// Check preference in JavaScript
const prefersReducedMotion = window.matchMedia(
  '(prefers-reduced-motion: reduce)'
).matches;

// Framer Motion integration
<motion.div
  animate={{ opacity: 1 }}
  transition={{
    duration: prefersReducedMotion ? 0 : 0.3,
  }}
/>
```

### Safe Animation Practices

```css
/* Prefer transform and opacity */
.animate-safe {
  transition: transform 0.2s, opacity 0.2s;
}

/* Avoid animations that can cause seizures */
/* No flashing more than 3 times per second */
```

---

## Forms

### Labels

```tsx
// Always associate labels with inputs
<div>
  <Label htmlFor="email">Email address</Label>
  <Input id="email" type="email" />
</div>

// For complex labels, use aria-labelledby
<fieldset>
  <legend id="payment-legend">Payment method</legend>
  <div role="radiogroup" aria-labelledby="payment-legend">
    <Radio value="card">Credit card</Radio>
    <Radio value="bank">Bank transfer</Radio>
  </div>
</fieldset>
```

### Error Messages

```tsx
<FormField
  name="email"
  render={({ field, fieldState }) => (
    <FormItem>
      <FormLabel>Email</FormLabel>
      <FormControl>
        <Input
          {...field}
          aria-invalid={!!fieldState.error}
          aria-describedby={fieldState.error ? 'email-error' : undefined}
        />
      </FormControl>
      {fieldState.error && (
        <FormMessage id="email-error" role="alert">
          {fieldState.error.message}
        </FormMessage>
      )}
    </FormItem>
  )}
/>
```

### Required Fields

```tsx
// Mark required fields
<Label>
  Email <span aria-hidden="true">*</span>
  <span className="sr-only">(required)</span>
</Label>
<Input required aria-required="true" />

// Or describe at form level
<p id="required-note">Fields marked with * are required</p>
<form aria-describedby="required-note">
```

### Autocomplete

```tsx
// Help users with autocomplete
<Input type="email" autoComplete="email" />
<Input type="password" autoComplete="current-password" />
<Input type="text" autoComplete="name" />
<Input type="tel" autoComplete="tel" />
```

---

## Testing

### Automated Testing

```bash
# Install axe-core for Jest
npm install --save-dev jest-axe

# Run accessibility tests
npm run test:a11y
```

```typescript
// __tests__/accessibility/components.test.tsx
import { axe, toHaveNoViolations } from 'jest-axe';
import { render } from '@testing-library/react';

expect.extend(toHaveNoViolations);

describe('Accessibility', () => {
  it('LoginForm has no violations', async () => {
    const { container } = render(<LoginForm />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('PricingPage has no violations', async () => {
    const { container } = render(<PricingPage />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
```

### Manual Testing Checklist

#### Keyboard
- [ ] Can reach all interactive elements with Tab
- [ ] Tab order is logical (left to right, top to bottom)
- [ ] Focus indicator is visible
- [ ] Can activate all buttons/links with Enter/Space
- [ ] Can close modals with Escape
- [ ] Focus is trapped in modals
- [ ] Focus returns to trigger after modal closes

#### Screen Reader
- [ ] Page has descriptive title
- [ ] Headings are in logical order
- [ ] Images have appropriate alt text
- [ ] Links/buttons have descriptive names
- [ ] Form fields have labels
- [ ] Errors are announced
- [ ] Dynamic content is announced

#### Visual
- [ ] Text meets contrast requirements
- [ ] Information isn't conveyed by color alone
- [ ] Page is usable at 200% zoom
- [ ] Page is usable with high contrast mode

#### Motion
- [ ] Animations respect prefers-reduced-motion
- [ ] No content flashes rapidly

### Screen Reader Testing

| Screen Reader | Browser | OS |
|---------------|---------|-----|
| VoiceOver | Safari | macOS |
| NVDA | Firefox, Chrome | Windows |
| JAWS | Chrome, Edge | Windows |
| TalkBack | Chrome | Android |
| VoiceOver | Safari | iOS |

---

## Component Patterns

### Buttons

```tsx
// Icon button
<Button aria-label="Delete item">
  <TrashIcon aria-hidden="true" />
</Button>

// Loading button
<Button disabled={isLoading}>
  {isLoading ? (
    <>
      <Spinner aria-hidden="true" />
      <span>Saving...</span>
    </>
  ) : (
    'Save'
  )}
</Button>
```

### Dialogs

```tsx
<Dialog>
  <DialogTrigger asChild>
    <Button>Open Settings</Button>
  </DialogTrigger>
  <DialogContent aria-labelledby="dialog-title" aria-describedby="dialog-description">
    <DialogHeader>
      <DialogTitle id="dialog-title">Settings</DialogTitle>
      <DialogDescription id="dialog-description">
        Manage your account settings here.
      </DialogDescription>
    </DialogHeader>
    {/* Content */}
    <DialogClose asChild>
      <Button>Close</Button>
    </DialogClose>
  </DialogContent>
</Dialog>
```

### Tabs

```tsx
<Tabs defaultValue="profile">
  <TabsList aria-label="Account settings">
    <TabsTrigger value="profile">Profile</TabsTrigger>
    <TabsTrigger value="security">Security</TabsTrigger>
  </TabsList>
  <TabsContent value="profile">
    <h2>Profile Settings</h2>
    {/* Content */}
  </TabsContent>
  <TabsContent value="security">
    <h2>Security Settings</h2>
    {/* Content */}
  </TabsContent>
</Tabs>
```

### Tables

```tsx
<table>
  <caption className="sr-only">User list</caption>
  <thead>
    <tr>
      <th scope="col">Name</th>
      <th scope="col">Email</th>
      <th scope="col">Role</th>
      <th scope="col">
        <span className="sr-only">Actions</span>
      </th>
    </tr>
  </thead>
  <tbody>
    {users.map(user => (
      <tr key={user.id}>
        <td>{user.name}</td>
        <td>{user.email}</td>
        <td>{user.role}</td>
        <td>
          <Button aria-label={`Edit ${user.name}`}>
            Edit
          </Button>
        </td>
      </tr>
    ))}
  </tbody>
</table>
```

---

## Resources

- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [WAI-ARIA Practices](https://www.w3.org/WAI/ARIA/apg/)
- [Radix UI Accessibility](https://www.radix-ui.com/docs/primitives/overview/accessibility)
- [Inclusive Components](https://inclusive-components.design/)
- [A11y Project Checklist](https://www.a11yproject.com/checklist/)
