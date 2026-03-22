/**
 * @fileoverview Tickets Page Object
 *
 * Page object for the tickets page, encapsulating all ticket-related interactions.
 *
 * @module e2e/pages/tickets.page
 */

import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from './base.page';

/**
 * Tickets page object
 */
export class TicketsPage extends BasePage {
  // Locators
  readonly createButton: Locator;
  readonly searchInput: Locator;
  readonly ticketsList: Locator;
  readonly emptyState: Locator;
  readonly filterStatus: Locator;

  constructor(page: Page) {
    super(page);

    this.createButton = page.getByRole('button', { name: /create ticket|new ticket/i });
    this.searchInput = page.getByPlaceholder(/search tickets/i);
    this.ticketsList = page.getByRole('region', { name: /tickets list|ticket table/i }); // Assumption: Table/List has aria-label
    // Fallback if region is not used, might need specific selector based on implementation
    
    // Using a broader selector for the list container if specific role isn't there
    this.ticketsList = page.locator('[data-testid="tickets-list"]');
    
    this.emptyState = page.getByText(/no tickets yet/i);
    this.filterStatus = page.getByRole('combobox', { name: /status/i });
  }

  /**
   * Navigate to tickets page
   */
  async goto(): Promise<void> {
    await super.goto('/dashboard/tickets');
  }

  /**
   * Expect tickets to be visible
   */
  async expectTicketsVisible(): Promise<void> {
    await expect(this.ticketsList).toBeVisible();
  }

  /**
   * Expect empty state
   */
  async expectEmptyState(): Promise<void> {
    await expect(this.emptyState).toBeVisible();
  }

  /**
   * Get a ticket row by title
   */
  getTicketRow(title: string): Locator {
    return this.ticketsList.getByText(title);
  }

  /**
   * Click on a ticket
   */
  async openTicket(title: string): Promise<void> {
    await this.getTicketRow(title).click();
  }
}
