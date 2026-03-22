import { createClient } from "@supabase/supabase-js";

// Ensure environment variables exist
const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || process.env.SUPABASE_URL;
const SUPABASE_SERVICE_ROLE_KEY = process.env.SUPABASE_SERVICE_ROLE_KEY;

if (!SUPABASE_URL || !SUPABASE_SERVICE_ROLE_KEY) {
  console.error("Missing Supabase URL or Service Role Key");
  process.exit(1);
}

// Service role client needed to read auth.users and bypass RLS for inserts
const supabase = createClient(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, {
  auth: {
    autoRefreshToken: false,
    persistSession: false,
  },
});

// Placeholder email sender
async function sendWelcomeEmail(email: string, name: string = "Builder") {
  console.log(`[EMAIL PLACEHOLDER] Sending welcome email to ${email}`);
  const subject = "Welcome to BuildBid! Let's build something great.";
  const body = `
Hi ${name},

Welcome to BuildBid! We are thrilled to have you on board.
Our vision is to revolutionize the construction bidding process by automating estimates and seamlessly connecting trades. 

We are currently in early development and would love to hear your feedback. 
Because you're one of our early users, you have access to high-touch customer service. Please reply directly to this email if you have any questions or need a hand getting set up!

Best,
The BuildBid Team
  `.trim();

  // In a real app, this would use Resend, SendGrid, etc.
  // Example: await resend.emails.send({ from: '...', to: email, subject, text: body });
  
  console.log(`[EMAIL PLACEHOLDER] Subject: ${subject}`);
  return true;
}

async function runOutreach() {
  console.log("Starting user outreach script...");

  // 1. Fetch recent users (e.g., signed up in the last 7 days)
  const sevenDaysAgo = new Date();
  sevenDaysAgo.setDate(sevenDaysAgo.getDate() - 7);

  const { data: users, error: usersError } = await supabase.auth.admin.listUsers();
  if (usersError) {
    console.error("Error fetching users:", usersError);
    return;
  }

  const recentUsers = users.users.filter(u => new Date(u.created_at) >= sevenDaysAgo);
  console.log(`Found ${recentUsers.length} recent signups.`);

  // 2. Fetch already contacted users to prevent spam
  const { data: contacted, error: contactedError } = await supabase
    .from("outreach_tracking")
    .select("user_id")
    .eq("email_type", "welcome_vision");

  if (contactedError) {
    console.error("Error fetching outreach tracking:", contactedError);
    return;
  }

  const contactedUserIds = new Set(contacted.map(c => c.user_id));

  // 3. Process each uncontacted recent user
  for (const user of recentUsers) {
    if (contactedUserIds.has(user.id)) {
      continue;
    }

    if (!user.email) continue;

    const name = user.user_metadata?.full_name || user.user_metadata?.name || "Builder";

    // Send the email
    const emailSent = await sendWelcomeEmail(user.email, name);

    if (emailSent) {
      // Record in tracking table
      const { error: insertError } = await supabase
        .from("outreach_tracking")
        .insert({
          user_id: user.id,
          email_type: "welcome_vision"
        });

      if (insertError) {
        console.error(`Failed to track outreach for user ${user.id}:`, insertError);
      } else {
        console.log(`Successfully reached out and tracked user ${user.email}.`);
      }
    }
  }

  console.log("Outreach script completed.");
}

runOutreach().catch(console.error);
