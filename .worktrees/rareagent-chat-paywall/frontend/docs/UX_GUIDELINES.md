# UX Guidelines

User experience standards and patterns for the JiraFlow frontend.

## Table of Contents

- [Design Principles](#design-principles)
- [Accessibility](#accessibility)
- [Loading States](#loading-states)
- [Error Handling](#error-handling)
- [Forms](#forms)
- [Navigation](#navigation)
- [Responsive Design](#responsive-design)
- [Feedback & Notifications](#feedback--notifications)

---

## Design Principles

### 1. Clarity Over Cleverness
- Use familiar patterns users already know
- Avoid jargon; use plain language
- Make the primary action obvious

### 2. Progressive Disclosure
- Show essential information first
- Reveal complexity only when needed
- Use expandable sections for advanced options

### 3. Immediate Feedback
- Respond to every user action within 100ms
- Show progress for operations > 1 second
- Confirm successful actions explicitly

### 4. Error Prevention
- Validate inputs as users type
- Disable invalid actions
- Use confirmation dialogs for destructive actions

### 5. Forgiveness
- Allow undo for destructive actions
- Auto-save user progress
- Preserve state on navigation

---

## Accessibility

### WCAG 2.1 AA Compliance

All components must meet WCAG 2.1 Level AA standards.

#### Color Contrast
```css
/* Minimum contrast ratios */
/* Normal text: 4.5:1 */
/* Large text (18px+ bold or 24px+): 3:1 */
/* UI components: 3:1 */

/* Our color tokens meet these requirements */
--foreground: 222.2 84% 4.9%;      /* Dark text */
--muted-foreground: 215.4 16.3% 46.9%; /* Secondary text - 4.5:1 */
```

#### Keyboard Navigation
- All interactive elements focusable with Tab
- Logical focus order (left-to-right, top-to-bottom)
- Visible focus indicators (2px solid ring)
- Escape closes modals/dropdowns
- Enter/Space activates buttons

#### Screen Reader Support
```tsx
// Always provide accessible names
<Button aria-label="Close dialog">
  <XIcon />
</Button>

// Use semantic HTML
<nav aria-label="Main navigation">
  <ul role="list">
    <li><a href="/dashboard">Dashboard</a></li>
  </ul>
</nav>

// Announce dynamic content
<div role="status" aria-live="polite">
  {notification}
</div>
```

#### Focus Management
```tsx
// Trap focus in modals
<Dialog>
  <DialogContent>
    {/* Focus trapped here */}
  </DialogContent>
</Dialog>

// Return focus after modal closes
const triggerRef = useRef<HTMLButtonElement>(null);
// Focus returns to trigger on close
```

### Testing Accessibility

```bash
# Automated testing
npm run test:a11y

# Manual testing checklist
- [ ] Navigate entire page with keyboard only
- [ ] Test with screen reader (VoiceOver/NVDA)
- [ ] Verify color contrast with browser devtools
- [ ] Test at 200% zoom
- [ ] Test with reduced motion preference
```

---

## Loading States

### Skeleton Loaders

Use skeleton loaders for content that takes > 200ms to load.

```tsx
import { Skeleton } from '@/components/ui/skeleton';

// Match the shape of actual content
function SubscriptionCardSkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-6 w-32" /> {/* Plan name */}
        <Skeleton className="h-4 w-48" /> {/* Description */}
      </CardHeader>
      <CardContent>
        <Skeleton className="h-8 w-24" /> {/* Price */}
        <Skeleton className="h-4 w-full mt-4" /> {/* Feature 1 */}
        <Skeleton className="h-4 w-3/4 mt-2" /> {/* Feature 2 */}
      </CardContent>
    </Card>
  );
}
```

### Button Loading States

```tsx
<Button disabled={isLoading}>
  {isLoading ? (
    <>
      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
      Processing...
    </>
  ) : (
    'Submit'
  )}
</Button>
```

### Progress Indicators

| Duration | Indicator |
|----------|-----------|
| < 200ms | None (instant) |
| 200ms - 1s | Spinner |
| 1s - 10s | Progress bar (if deterministic) |
| > 10s | Progress with cancel option |

### Optimistic Updates

```tsx
// Show success immediately, rollback on error
const mutation = useMutation({
  mutationFn: updateProfile,
  onMutate: async (newData) => {
    // Cancel outgoing queries
    await queryClient.cancelQueries(['profile']);

    // Snapshot current value
    const previous = queryClient.getQueryData(['profile']);

    // Optimistically update
    queryClient.setQueryData(['profile'], newData);

    return { previous };
  },
  onError: (err, newData, context) => {
    // Rollback on error
    queryClient.setQueryData(['profile'], context.previous);
    toast.error('Failed to update profile');
  },
});
```

---

## Error Handling

### Error Message Guidelines

| Do | Don't |
|----|-------|
| "Email address is already registered" | "Error 409" |
| "Password must be at least 8 characters" | "Invalid input" |
| "Unable to connect. Check your internet." | "Network error" |
| "Session expired. Please sign in again." | "401 Unauthorized" |

### Error Display Patterns

#### Inline Field Errors
```tsx
<FormField
  name="email"
  render={({ field, fieldState }) => (
    <FormItem>
      <FormLabel>Email</FormLabel>
      <FormControl>
        <Input {...field} aria-invalid={!!fieldState.error} />
      </FormControl>
      {fieldState.error && (
        <FormMessage role="alert">
          {fieldState.error.message}
        </FormMessage>
      )}
    </FormItem>
  )}
/>
```

#### Toast Notifications
```tsx
// Success
toast.success('Changes saved successfully');

// Error with action
toast.error('Failed to save changes', {
  action: {
    label: 'Retry',
    onClick: () => mutation.mutate(),
  },
});
```

#### Error Boundaries
```tsx
// Wrap sections that might fail
<ErrorBoundary
  fallback={<ErrorFallback />}
  onError={(error) => logError(error)}
>
  <DashboardContent />
</ErrorBoundary>
```

### Empty States

Always provide helpful empty states:

```tsx
function EmptyTicketList() {
  return (
    <div className="text-center py-12">
      <InboxIcon className="mx-auto h-12 w-12 text-muted-foreground" />
      <h3 className="mt-4 text-lg font-medium">No tickets yet</h3>
      <p className="mt-2 text-muted-foreground">
        Get started by connecting your Jira workspace.
      </p>
      <Button className="mt-4">
        Connect Jira
      </Button>
    </div>
  );
}
```

---

## Forms

### Validation Timing

| When | What |
|------|------|
| On blur | Validate field after user leaves |
| On change | Validate only if field was already invalid |
| On submit | Validate all fields, focus first error |

### Form Layout

```tsx
// Single column for simple forms
<form className="space-y-4 max-w-md">
  <FormField name="email" />
  <FormField name="password" />
  <Button type="submit">Sign In</Button>
</form>

// Two columns for complex forms (desktop only)
<form className="grid grid-cols-1 md:grid-cols-2 gap-4">
  <FormField name="firstName" />
  <FormField name="lastName" />
  <FormField name="email" className="md:col-span-2" />
</form>
```

### Required vs Optional Fields

```tsx
// Mark optional fields, not required (most fields are required)
<FormLabel>
  Company Name <span className="text-muted-foreground">(optional)</span>
</FormLabel>
```

### Submit Button Placement

- Primary action on the right (or full width on mobile)
- Secondary action (Cancel) on the left
- Destructive actions require confirmation

```tsx
<div className="flex justify-end gap-2">
  <Button variant="ghost" onClick={onCancel}>
    Cancel
  </Button>
  <Button type="submit">
    Save Changes
  </Button>
</div>
```

---

## Navigation

### Breadcrumbs

Use for hierarchical navigation > 2 levels deep:

```tsx
<Breadcrumb>
  <BreadcrumbList>
    <BreadcrumbItem>
      <BreadcrumbLink href="/dashboard">Dashboard</BreadcrumbLink>
    </BreadcrumbItem>
    <BreadcrumbSeparator />
    <BreadcrumbItem>
      <BreadcrumbLink href="/dashboard/settings">Settings</BreadcrumbLink>
    </BreadcrumbItem>
    <BreadcrumbSeparator />
    <BreadcrumbItem>
      <BreadcrumbPage>Billing</BreadcrumbPage>
    </BreadcrumbItem>
  </BreadcrumbList>
</Breadcrumb>
```

### Tab Navigation

For switching views within a page:

```tsx
<Tabs defaultValue="overview">
  <TabsList>
    <TabsTrigger value="overview">Overview</TabsTrigger>
    <TabsTrigger value="usage">Usage</TabsTrigger>
    <TabsTrigger value="invoices">Invoices</TabsTrigger>
  </TabsList>
  <TabsContent value="overview">...</TabsContent>
</Tabs>
```

### Mobile Navigation

- Use bottom navigation for primary actions
- Hamburger menu for secondary navigation
- Swipe gestures for common actions

---

## Responsive Design

### Breakpoints

```css
/* Tailwind defaults */
sm: 640px   /* Large phones */
md: 768px   /* Tablets */
lg: 1024px  /* Laptops */
xl: 1280px  /* Desktops */
2xl: 1536px /* Large screens */
```

### Mobile-First Approach

```tsx
// Start with mobile, add complexity for larger screens
<div className="
  grid grid-cols-1          /* Mobile: single column */
  md:grid-cols-2            /* Tablet: two columns */
  lg:grid-cols-3            /* Desktop: three columns */
  gap-4
">
```

### Touch Targets

Minimum touch target size: 44x44px

```tsx
// Ensure adequate touch targets
<Button className="min-h-[44px] min-w-[44px]">
  <Icon />
</Button>
```

### Content Priority

| Screen | Show | Hide |
|--------|------|------|
| Mobile | Essential content only | Secondary info, sidebars |
| Tablet | Primary + secondary | Tertiary content |
| Desktop | All content | Nothing |

---

## Feedback & Notifications

### Toast Notifications

```tsx
// Position: top-right on desktop, bottom on mobile
<Toaster position="top-right" />

// Duration guidelines
toast.success('Saved', { duration: 3000 });      // Auto-dismiss
toast.error('Failed', { duration: 5000 });       // Longer for errors
toast.loading('Saving...', { duration: Infinity }); // Manual dismiss
```

### Confirmation Dialogs

Use for:
- Destructive actions (delete, cancel subscription)
- Actions that can't be undone
- Actions with significant consequences

```tsx
<AlertDialog>
  <AlertDialogTrigger asChild>
    <Button variant="destructive">Delete Account</Button>
  </AlertDialogTrigger>
  <AlertDialogContent>
    <AlertDialogHeader>
      <AlertDialogTitle>Delete your account?</AlertDialogTitle>
      <AlertDialogDescription>
        This will permanently delete your account and all data.
        This action cannot be undone.
      </AlertDialogDescription>
    </AlertDialogHeader>
    <AlertDialogFooter>
      <AlertDialogCancel>Cancel</AlertDialogCancel>
      <AlertDialogAction className="bg-destructive">
        Delete Account
      </AlertDialogAction>
    </AlertDialogFooter>
  </AlertDialogContent>
</AlertDialog>
```

### Success States

Always confirm successful actions:

```tsx
// Form submission
<SuccessMessage>
  <CheckCircle className="h-12 w-12 text-green-500" />
  <h3>Payment Successful</h3>
  <p>Your subscription is now active.</p>
  <Button onClick={() => router.push('/dashboard')}>
    Go to Dashboard
  </Button>
</SuccessMessage>
```

---

## Component Checklist

Before shipping a component, verify:

- [ ] Works with keyboard only
- [ ] Has visible focus states
- [ ] Screen reader announces correctly
- [ ] Loading state implemented
- [ ] Error state implemented
- [ ] Empty state implemented
- [ ] Responsive on all breakpoints
- [ ] Touch targets >= 44px on mobile
- [ ] Animations respect reduced motion preference
- [ ] Color contrast meets WCAG AA
