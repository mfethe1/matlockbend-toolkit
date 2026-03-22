/**
 * @fileoverview Component Testing Helpers
 *
 * Specialized utilities for testing common component patterns:
 * - Form testing
 * - Dialog/Modal testing
 * - Table testing
 * - List testing
 * - Navigation testing
 *
 * @module __tests__/utils/component-helpers
 *
 * @example
 * import {
 *   FormTester,
 *   DialogTester,
 *   TableTester,
 * } from '@/__tests__/utils/component-helpers';
 *
 * test('form submits correctly', async () => {
 *   const form = new FormTester(screen);
 *   await form.fillField('email', 'test@example.com');
 *   await form.submit();
 *   expect(form.getErrors()).toHaveLength(0);
 * });
 */

import { screen, within, fireEvent, waitFor } from '@testing-library/react';
import userEvent, { UserEvent } from '@testing-library/user-event';

// =============================================================================
// Types
// =============================================================================

export interface FormField {
  name: string;
  label?: string;
  type: 'text' | 'email' | 'password' | 'number' | 'select' | 'checkbox' | 'radio' | 'textarea';
  testId?: string;
}

export interface TableColumn {
  header: string;
  accessor?: string;
}

// =============================================================================
// Form Tester
// =============================================================================

/**
 * Helper class for testing forms
 */
export class FormTester {
  private container: HTMLElement;
  private user: UserEvent;

  constructor(container: HTMLElement = document.body) {
    this.container = container;
    this.user = userEvent.setup();
  }

  /**
   * Get a form field by name, label, or testId
   */
  getField(
    nameOrLabel: string,
    type: FormField['type'] = 'text'
  ): HTMLElement | null {
    // Try by label
    try {
      return within(this.container).getByLabelText(nameOrLabel);
    } catch {
      // Continue
    }

    // Try by name attribute
    try {
      return this.container.querySelector(`[name="${nameOrLabel}"]`);
    } catch {
      // Continue
    }

    // Try by testId
    try {
      return within(this.container).getByTestId(nameOrLabel);
    } catch {
      // Continue
    }

    // Try by placeholder
    try {
      return within(this.container).getByPlaceholderText(nameOrLabel);
    } catch {
      return null;
    }
  }

  /**
   * Fill a text/email/password field
   */
  async fillField(nameOrLabel: string, value: string): Promise<void> {
    const field = this.getField(nameOrLabel);
    if (!field) {
      throw new Error(`Field "${nameOrLabel}" not found`);
    }

    await this.user.clear(field);
    await this.user.type(field, value);
  }

  /**
   * Select an option from a select field
   */
  async selectOption(nameOrLabel: string, optionText: string): Promise<void> {
    const field = this.getField(nameOrLabel, 'select');
    if (!field) {
      throw new Error(`Select field "${nameOrLabel}" not found`);
    }

    await this.user.click(field);

    // Handle custom select components (like Radix)
    const option = await screen.findByRole('option', { name: optionText });
    await this.user.click(option);
  }

  /**
   * Toggle a checkbox
   */
  async toggleCheckbox(nameOrLabel: string): Promise<void> {
    const field = this.getField(nameOrLabel, 'checkbox');
    if (!field) {
      throw new Error(`Checkbox "${nameOrLabel}" not found`);
    }

    await this.user.click(field);
  }

  /**
   * Select a radio option
   */
  async selectRadio(groupName: string, value: string): Promise<void> {
    const radio = this.container.querySelector(
      `input[type="radio"][name="${groupName}"][value="${value}"]`
    );
    if (!radio) {
      throw new Error(`Radio "${groupName}" with value "${value}" not found`);
    }

    await this.user.click(radio);
  }

  /**
   * Fill multiple fields at once
   */
  async fillFields(fields: Record<string, string>): Promise<void> {
    for (const [name, value] of Object.entries(fields)) {
      await this.fillField(name, value);
    }
  }

  /**
   * Submit the form
   */
  async submit(): Promise<void> {
    // Try submit button
    const submitButton =
      within(this.container).queryByRole('button', { name: /submit/i }) ||
      within(this.container).queryByRole('button', { name: /save/i }) ||
      within(this.container).queryByRole('button', { name: /create/i }) ||
      within(this.container).queryByRole('button', { name: /update/i }) ||
      this.container.querySelector('button[type="submit"]');

    if (submitButton) {
      await this.user.click(submitButton);
      return;
    }

    // Try form submit
    const form = this.container.querySelector('form');
    if (form) {
      fireEvent.submit(form);
    }
  }

  /**
   * Get all validation errors
   */
  getErrors(): string[] {
    const errors: string[] = [];

    // Check for error messages with role="alert"
    const alerts = this.container.querySelectorAll('[role="alert"]');
    alerts.forEach((alert) => {
      if (alert.textContent) {
        errors.push(alert.textContent);
      }
    });

    // Check for aria-invalid fields
    const invalidFields = this.container.querySelectorAll('[aria-invalid="true"]');
    invalidFields.forEach((field) => {
      const errorId = field.getAttribute('aria-describedby');
      if (errorId) {
        const errorEl = document.getElementById(errorId);
        if (errorEl?.textContent) {
          errors.push(errorEl.textContent);
        }
      }
    });

    // Check for common error classes
    const errorElements = this.container.querySelectorAll(
      '.error, .field-error, [data-error], .text-destructive'
    );
    errorElements.forEach((el) => {
      if (el.textContent && !errors.includes(el.textContent)) {
        errors.push(el.textContent);
      }
    });

    return errors;
  }

  /**
   * Check if form has errors
   */
  hasErrors(): boolean {
    return this.getErrors().length > 0;
  }

  /**
   * Get error for specific field
   */
  getFieldError(nameOrLabel: string): string | null {
    const field = this.getField(nameOrLabel);
    if (!field) return null;

    const errorId = field.getAttribute('aria-describedby');
    if (errorId) {
      const errorEl = document.getElementById(errorId);
      return errorEl?.textContent || null;
    }

    return null;
  }

  /**
   * Check if form is valid
   */
  isValid(): boolean {
    return !this.hasErrors();
  }

  /**
   * Reset the form
   */
  async reset(): Promise<void> {
    const resetButton = within(this.container).queryByRole('button', {
      name: /reset|cancel|clear/i,
    });

    if (resetButton) {
      await this.user.click(resetButton);
      return;
    }

    const form = this.container.querySelector('form');
    if (form) {
      form.reset();
    }
  }

  /**
   * Get field value
   */
  getFieldValue(nameOrLabel: string): string | boolean | null {
    const field = this.getField(nameOrLabel) as HTMLInputElement;
    if (!field) return null;

    if (field.type === 'checkbox') {
      return field.checked;
    }

    return field.value;
  }
}

// =============================================================================
// Dialog/Modal Tester
// =============================================================================

/**
 * Helper class for testing dialogs and modals
 */
export class DialogTester {
  private user: UserEvent;

  constructor() {
    this.user = userEvent.setup();
  }

  /**
   * Open a dialog by clicking a trigger
   */
  async open(triggerText: string | RegExp): Promise<HTMLElement | null> {
    const trigger = screen.getByRole('button', { name: triggerText });
    await this.user.click(trigger);

    // Wait for dialog to appear
    return waitFor(() => screen.getByRole('dialog'));
  }

  /**
   * Get the currently open dialog
   */
  getDialog(): HTMLElement | null {
    return screen.queryByRole('dialog');
  }

  /**
   * Check if dialog is open
   */
  isOpen(): boolean {
    return this.getDialog() !== null;
  }

  /**
   * Get dialog title
   */
  getTitle(): string | null {
    const dialog = this.getDialog();
    if (!dialog) return null;

    const title = within(dialog).queryByRole('heading');
    return title?.textContent || null;
  }

  /**
   * Get dialog description
   */
  getDescription(): string | null {
    const dialog = this.getDialog();
    if (!dialog) return null;

    const desc = dialog.querySelector('[role="document"], .dialog-description');
    return desc?.textContent || null;
  }

  /**
   * Close the dialog
   */
  async close(): Promise<void> {
    const dialog = this.getDialog();
    if (!dialog) return;

    // Try close button
    const closeButton =
      within(dialog).queryByRole('button', { name: /close/i }) ||
      within(dialog).queryByLabelText(/close/i) ||
      dialog.querySelector('[aria-label="Close"]');

    if (closeButton) {
      await this.user.click(closeButton);
      return;
    }

    // Try escape key
    await this.user.keyboard('{Escape}');
  }

  /**
   * Confirm the dialog (click primary action)
   */
  async confirm(): Promise<void> {
    const dialog = this.getDialog();
    if (!dialog) return;

    const confirmButton =
      within(dialog).queryByRole('button', { name: /confirm|ok|yes|save|submit|delete|remove/i });

    if (confirmButton) {
      await this.user.click(confirmButton);
    }
  }

  /**
   * Cancel the dialog
   */
  async cancel(): Promise<void> {
    const dialog = this.getDialog();
    if (!dialog) return;

    const cancelButton = within(dialog).queryByRole('button', {
      name: /cancel|no|dismiss/i,
    });

    if (cancelButton) {
      await this.user.click(cancelButton);
    }
  }

  /**
   * Get form inside dialog
   */
  getForm(): FormTester | null {
    const dialog = this.getDialog();
    if (!dialog) return null;

    return new FormTester(dialog);
  }

  /**
   * Wait for dialog to close
   */
  async waitForClose(): Promise<void> {
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    });
  }
}

// =============================================================================
// Table Tester
// =============================================================================

/**
 * Helper class for testing tables
 */
export class TableTester {
  private container: HTMLElement;
  private user: UserEvent;

  constructor(container: HTMLElement = document.body) {
    this.container = container;
    this.user = userEvent.setup();
  }

  /**
   * Get the table element
   */
  getTable(): HTMLTableElement | null {
    return this.container.querySelector('table');
  }

  /**
   * Get all column headers
   */
  getHeaders(): string[] {
    const table = this.getTable();
    if (!table) return [];

    const headers = table.querySelectorAll('th');
    return Array.from(headers).map((th) => th.textContent || '');
  }

  /**
   * Get row count (excluding header)
   */
  getRowCount(): number {
    const table = this.getTable();
    if (!table) return 0;

    return table.querySelectorAll('tbody tr').length;
  }

  /**
   * Get all rows as arrays of cell values
   */
  getRows(): string[][] {
    const table = this.getTable();
    if (!table) return [];

    const rows = table.querySelectorAll('tbody tr');
    return Array.from(rows).map((row) => {
      const cells = row.querySelectorAll('td');
      return Array.from(cells).map((cell) => cell.textContent || '');
    });
  }

  /**
   * Get a specific row by index
   */
  getRow(index: number): string[] {
    const rows = this.getRows();
    return rows[index] || [];
  }

  /**
   * Get cell value by row and column index
   */
  getCell(rowIndex: number, colIndex: number): string {
    const row = this.getRow(rowIndex);
    return row[colIndex] || '';
  }

  /**
   * Get cell value by row index and column header
   */
  getCellByHeader(rowIndex: number, header: string): string {
    const headers = this.getHeaders();
    const colIndex = headers.findIndex(
      (h) => h.toLowerCase() === header.toLowerCase()
    );
    if (colIndex === -1) return '';
    return this.getCell(rowIndex, colIndex);
  }

  /**
   * Find rows matching a condition
   */
  findRows(predicate: (row: string[]) => boolean): string[][] {
    return this.getRows().filter(predicate);
  }

  /**
   * Find row containing text
   */
  findRowWithText(text: string): string[] | null {
    const rows = this.getRows();
    return (
      rows.find((row) =>
        row.some((cell) => cell.toLowerCase().includes(text.toLowerCase()))
      ) || null
    );
  }

  /**
   * Sort by column (click header)
   */
  async sortBy(headerText: string): Promise<void> {
    const table = this.getTable();
    if (!table) return;

    const header = Array.from(table.querySelectorAll('th')).find(
      (th) => th.textContent?.toLowerCase() === headerText.toLowerCase()
    );

    if (header) {
      await this.user.click(header);
    }
  }

  /**
   * Select a row by index
   */
  async selectRow(index: number): Promise<void> {
    const table = this.getTable();
    if (!table) return;

    const rows = table.querySelectorAll('tbody tr');
    const row = rows[index];
    if (!row) return;

    const checkbox = row.querySelector('input[type="checkbox"]');
    if (checkbox) {
      await this.user.click(checkbox);
    } else {
      await this.user.click(row);
    }
  }

  /**
   * Click action button in a row
   */
  async clickRowAction(rowIndex: number, actionName: string): Promise<void> {
    const table = this.getTable();
    if (!table) return;

    const rows = table.querySelectorAll('tbody tr');
    const row = rows[rowIndex];
    if (!row) return;

    const actionButton = within(row as HTMLElement).queryByRole('button', {
      name: new RegExp(actionName, 'i'),
    });

    if (actionButton) {
      await this.user.click(actionButton);
    }
  }

  /**
   * Get pagination info
   */
  getPaginationInfo(): { currentPage: number; totalPages: number } | null {
    const pagination = this.container.querySelector('[aria-label*="pagination"], .pagination');
    if (!pagination) return null;

    const text = pagination.textContent || '';
    const match = text.match(/(\d+)\s*(of|\/)\s*(\d+)/);
    if (match) {
      return {
        currentPage: parseInt(match[1], 10),
        totalPages: parseInt(match[3], 10),
      };
    }

    return null;
  }

  /**
   * Go to next page
   */
  async nextPage(): Promise<void> {
    const nextButton = this.container.querySelector(
      '[aria-label*="next"], [aria-label*="Next"], button:has-text("Next")'
    );
    if (nextButton) {
      await this.user.click(nextButton);
    }
  }

  /**
   * Go to previous page
   */
  async previousPage(): Promise<void> {
    const prevButton = this.container.querySelector(
      '[aria-label*="previous"], [aria-label*="Previous"], button:has-text("Previous")'
    );
    if (prevButton) {
      await this.user.click(prevButton);
    }
  }
}

// =============================================================================
// List Tester
// =============================================================================

/**
 * Helper class for testing lists
 */
export class ListTester {
  private container: HTMLElement;
  private user: UserEvent;

  constructor(container: HTMLElement = document.body) {
    this.container = container;
    this.user = userEvent.setup();
  }

  /**
   * Get the list element
   */
  getList(): HTMLElement | null {
    return (
      this.container.querySelector('[role="list"]') ||
      this.container.querySelector('ul') ||
      this.container.querySelector('ol')
    );
  }

  /**
   * Get all list items
   */
  getItems(): HTMLElement[] {
    const list = this.getList();
    if (!list) return [];

    const items = list.querySelectorAll('[role="listitem"], li');
    return Array.from(items) as HTMLElement[];
  }

  /**
   * Get item count
   */
  getItemCount(): number {
    return this.getItems().length;
  }

  /**
   * Get item texts
   */
  getItemTexts(): string[] {
    return this.getItems().map((item) => item.textContent || '');
  }

  /**
   * Get item by index
   */
  getItem(index: number): HTMLElement | null {
    const items = this.getItems();
    return items[index] || null;
  }

  /**
   * Find item containing text
   */
  findItem(text: string): HTMLElement | null {
    const items = this.getItems();
    return (
      items.find((item) =>
        item.textContent?.toLowerCase().includes(text.toLowerCase())
      ) || null
    );
  }

  /**
   * Click an item
   */
  async clickItem(indexOrText: number | string): Promise<void> {
    const item =
      typeof indexOrText === 'number'
        ? this.getItem(indexOrText)
        : this.findItem(indexOrText);

    if (item) {
      await this.user.click(item);
    }
  }

  /**
   * Check if list is empty
   */
  isEmpty(): boolean {
    return this.getItemCount() === 0;
  }

  /**
   * Get empty state message
   */
  getEmptyMessage(): string | null {
    const emptyState = this.container.querySelector(
      '[data-empty], .empty-state, [role="status"]'
    );
    return emptyState?.textContent || null;
  }
}

// =============================================================================
// Navigation Tester
// =============================================================================

/**
 * Helper class for testing navigation
 */
export class NavigationTester {
  private user: UserEvent;

  constructor() {
    this.user = userEvent.setup();
  }

  /**
   * Get navigation element
   */
  getNav(): HTMLElement | null {
    return screen.queryByRole('navigation');
  }

  /**
   * Get all navigation links
   */
  getLinks(): HTMLElement[] {
    const nav = this.getNav();
    if (!nav) return [];

    const links = nav.querySelectorAll('a, [role="link"]');
    return Array.from(links) as HTMLElement[];
  }

  /**
   * Get link texts
   */
  getLinkTexts(): string[] {
    return this.getLinks().map((link) => link.textContent || '');
  }

  /**
   * Find link by text
   */
  findLink(text: string): HTMLElement | null {
    return (
      this.getLinks().find((link) =>
        link.textContent?.toLowerCase().includes(text.toLowerCase())
      ) || null
    );
  }

  /**
   * Click a navigation link
   */
  async clickLink(text: string): Promise<void> {
    const link = this.findLink(text);
    if (link) {
      await this.user.click(link);
    }
  }

  /**
   * Get current/active link
   */
  getActiveLink(): HTMLElement | null {
    const links = this.getLinks();
    return (
      links.find(
        (link) =>
          link.getAttribute('aria-current') === 'page' ||
          link.classList.contains('active')
      ) || null
    );
  }

  /**
   * Get breadcrumbs
   */
  getBreadcrumbs(): string[] {
    const breadcrumb = screen.queryByRole('navigation', {
      name: /breadcrumb/i,
    });
    if (!breadcrumb) return [];

    const items = breadcrumb.querySelectorAll('li, [role="listitem"]');
    return Array.from(items).map((item) => item.textContent || '');
  }

  /**
   * Get tabs
   */
  getTabs(): HTMLElement[] {
    return screen.queryAllByRole('tab');
  }

  /**
   * Get active tab
   */
  getActiveTab(): HTMLElement | null {
    const tabs = this.getTabs();
    return (
      tabs.find((tab) => tab.getAttribute('aria-selected') === 'true') || null
    );
  }

  /**
   * Click a tab
   */
  async clickTab(tabName: string): Promise<void> {
    const tab = screen.queryByRole('tab', { name: new RegExp(tabName, 'i') });
    if (tab) {
      await this.user.click(tab);
    }
  }
}

// =============================================================================
// Export
// =============================================================================

export default {
  FormTester,
  DialogTester,
  TableTester,
  ListTester,
  NavigationTester,
};
