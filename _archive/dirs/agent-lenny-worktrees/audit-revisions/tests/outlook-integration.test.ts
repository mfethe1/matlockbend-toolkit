import { describe, it, expect } from "vitest";
import {
  generateBidInvitationEmail,
  generateFollowUpEmail,
  parseBidResponse,
  matchSubsToPackage,
  isOutlookConfigured,
  type BidInvitation,
  type Subcontractor,
} from "@/lib/outlook-integration";

describe("outlook-integration", () => {
  describe("generateBidInvitationEmail", () => {
    const invitation: BidInvitation = {
      subcontractorName: "Smith Concrete LLC",
      subcontractorEmail: "bids@smithconcrete.com",
      projectName: "Spring Lake Village Phase 2",
      tradePackage: "Concrete",
      divisionCode: "03",
      scopeSummary: "All flatwork, foundations, curbs, and gutters for 48-lot residential subdivision.",
      bidDeadline: "March 15, 2026",
      estimatedValue: 450000,
    };

    it("generates a valid email draft", () => {
      const draft = generateBidInvitationEmail(invitation);
      expect(draft.to).toEqual(["bids@smithconcrete.com"]);
      expect(draft.subject).toContain("Bid Invitation");
      expect(draft.subject).toContain("Spring Lake Village");
      expect(draft.subject).toContain("Div 03");
      expect(draft.bodyType).toBe("html");
      expect(draft.importance).toBe("high");
    });

    it("includes project details in body", () => {
      const draft = generateBidInvitationEmail(invitation);
      expect(draft.body).toContain("Smith Concrete LLC");
      expect(draft.body).toContain("Spring Lake Village Phase 2");
      expect(draft.body).toContain("Division 03");
      expect(draft.body).toContain("Concrete");
      expect(draft.body).toContain("March 15, 2026");
    });

    it("includes estimated value when provided", () => {
      const draft = generateBidInvitationEmail(invitation);
      expect(draft.body).toContain("450,000");
    });

    it("omits value when not provided", () => {
      const noValue = { ...invitation, estimatedValue: undefined };
      const draft = generateBidInvitationEmail(noValue);
      expect(draft.body).not.toContain("Estimated Scope Value");
    });

    it("includes scope summary", () => {
      const draft = generateBidInvitationEmail(invitation);
      expect(draft.body).toContain("flatwork, foundations, curbs");
    });

    it("includes unsubscribe option", () => {
      const draft = generateBidInvitationEmail(invitation);
      expect(draft.body).toContain("UNSUBSCRIBE");
    });
  });

  describe("generateFollowUpEmail", () => {
    const invitation: BidInvitation = {
      subcontractorName: "ABC Electric",
      subcontractorEmail: "quotes@abcelectric.com",
      projectName: "Oak Ridge Retail Center",
      tradePackage: "Electrical",
      divisionCode: "26",
      scopeSummary: "Complete electrical package.",
      bidDeadline: "March 20, 2026",
    };

    it("generates reminder with correct urgency", () => {
      const reminder = generateFollowUpEmail(invitation, 1, 7);
      expect(reminder.subject).toContain("Reminder #1");
      expect(reminder.importance).toBe("normal");
    });

    it("generates final reminder for 2 days or less", () => {
      const final = generateFollowUpEmail(invitation, 3, 1);
      expect(final.subject).toContain("FINAL REMINDER");
      expect(final.importance).toBe("high");
    });

    it("includes days remaining", () => {
      const reminder = generateFollowUpEmail(invitation, 1, 5);
      expect(reminder.body).toContain("5 days remaining");
    });
  });

  describe("parseBidResponse", () => {
    it("extracts dollar amounts from bid email", () => {
      const body = "Please find our bid of $125,000.00 for the concrete scope. This includes $85,000 for flatwork and $40,000 for foundations.";
      const result = parseBidResponse(body);
      expect(result.amounts).toContain(125000);
      expect(result.amounts).toContain(85000);
      expect(result.amounts).toContain(40000);
      expect(result.isDecline).toBe(false);
    });

    it("detects decline responses", () => {
      const body = "Thank you for the invitation, but we are not bidding on this project at this time.";
      const result = parseBidResponse(body);
      expect(result.isDecline).toBe(true);
      expect(result.amounts).toHaveLength(0);
    });

    it("detects no-bid responses", () => {
      const body = "We'll have to pass on this one. No bid.";
      const result = parseBidResponse(body);
      expect(result.isDecline).toBe(true);
    });

    it("detects extension requests", () => {
      const body = "Can we get a few more days? We need additional time to get pricing from our suppliers.";
      const result = parseBidResponse(body);
      expect(result.isExtensionRequest).toBe(true);
    });

    it("detects attachment indicators", () => {
      const body = "Please see the attached bid form with our pricing.";
      const result = parseBidResponse(body);
      expect(result.hasAttachment).toBe(true);
    });

    it("filters trivial amounts", () => {
      const body = "Our total bid is $250,000. We charge $50 for delivery.";
      const result = parseBidResponse(body);
      expect(result.amounts).toContain(250000);
      expect(result.amounts).not.toContain(50); // Too small
    });

    it("provides raw excerpt", () => {
      const body = "<p>Here is our bid: <b>$100,000</b></p>";
      const result = parseBidResponse(body);
      expect(result.rawExcerpt).toContain("Here is our bid");
      expect(result.rawExcerpt).not.toContain("<p>"); // HTML stripped
    });
  });

  describe("matchSubsToPackage", () => {
    const subs: Subcontractor[] = [
      {
        id: "sub-1",
        name: "John Smith",
        companyName: "Smith Concrete",
        email: "john@smith.com",
        trades: ["03"],
        region: "Indiana",
        rating: 5,
        winRate: 0.8,
        status: "active",
        createdAt: "2026-01-01",
      },
      {
        id: "sub-2",
        name: "Jane Doe",
        companyName: "Doe Concrete",
        email: "jane@doe.com",
        trades: ["03", "31"],
        region: "Indiana",
        rating: 4,
        winRate: 0.6,
        status: "active",
        createdAt: "2026-01-01",
      },
      {
        id: "sub-3",
        name: "Bob Electric",
        companyName: "Bob's Electric",
        email: "bob@electric.com",
        trades: ["26"],
        region: "Indiana",
        rating: 5,
        status: "active",
        createdAt: "2026-01-01",
      },
      {
        id: "sub-4",
        name: "Inactive Co",
        companyName: "Old Concrete",
        email: "old@concrete.com",
        trades: ["03"],
        region: "Indiana",
        rating: 3,
        status: "inactive",
        createdAt: "2026-01-01",
      },
      {
        id: "sub-5",
        name: "Ohio Concrete",
        companyName: "Ohio Co",
        email: "ohio@concrete.com",
        trades: ["03"],
        region: "Ohio",
        rating: 5,
        status: "active",
        createdAt: "2026-01-01",
      },
    ];

    it("matches subs by trade division", () => {
      const matches = matchSubsToPackage(subs, "03");
      expect(matches.length).toBe(3); // Smith, Doe, Ohio (not inactive)
      expect(matches.map((s) => s.id)).not.toContain("sub-4"); // Inactive excluded
    });

    it("filters by region when specified", () => {
      const matches = matchSubsToPackage(subs, "03", "Indiana");
      expect(matches.length).toBe(2); // Smith and Doe only
      expect(matches.map((s) => s.id)).not.toContain("sub-5"); // Ohio excluded
    });

    it("sorts by rating then win rate", () => {
      const matches = matchSubsToPackage(subs, "03", "Indiana");
      expect(matches[0].id).toBe("sub-1"); // Rating 5, winRate 0.8
      expect(matches[1].id).toBe("sub-2"); // Rating 4, winRate 0.6
    });

    it("excludes inactive and do_not_contact subs", () => {
      const matches = matchSubsToPackage(subs, "03");
      const ids = matches.map((s) => s.id);
      expect(ids).not.toContain("sub-4");
    });

    it("returns empty for no matches", () => {
      const matches = matchSubsToPackage(subs, "22"); // Plumbing — nobody
      expect(matches).toHaveLength(0);
    });

    it("handles subs with multiple trades", () => {
      const earthworkMatches = matchSubsToPackage(subs, "31");
      expect(earthworkMatches.length).toBe(1);
      expect(earthworkMatches[0].id).toBe("sub-2"); // Jane has 03 AND 31
    });
  });

  describe("isOutlookConfigured", () => {
    it("returns false when env vars not set", () => {
      // In test env, these won't be set
      expect(isOutlookConfigured()).toBe(false);
    });
  });
});
