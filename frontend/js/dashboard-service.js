
import { api } from "./api.js";


export async function getDashboardData() {

    const [
        workingHours,
        workStatus,
        earnings,
        employees,
        inbox,
        inboxStatistics,
        unreadMessages,
        recentDocuments

    ] = await Promise.all([

        api.get("/time/monthly"),

        api.get("/time/status"),

        api.get("/earnings/monthly"),

        api.get("/employees"),

        api.get("/inbox?limit=3"),

        api.get("/inbox/statistics"),

        api.get("/messages/unread"),

        api.get("/documents?limit=3")

    ]);


    const unreadEmails =
        inboxStatistics.unread_emails ??
        inboxStatistics.unread_count ??
        inboxStatistics.unread;

    if (!Number.isInteger(unreadEmails)) {
        throw new Error(
            "Invalid inbox statistics response."
        );
    }


    return {

        workingHours: {
            working_seconds:
                workingHours.working_seconds,

            break_seconds:
                workingHours.break_seconds,

            status:
                workStatus.status
        },

        earnings: {
            hourly_wage_cents:
                earnings.hourly_wage_cents,

            gross_earnings_cents:
                earnings.gross_earnings_cents
        },

        employees: employees,

        emails: inbox.emails,

        unreadEmails: unreadEmails,

        unreadMessages:
            unreadMessages.unread_count,

        recentDocuments:
            recentDocuments.documents
    };
}
