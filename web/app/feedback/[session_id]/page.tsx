import FeedbackPage from "./client";

export function generateStaticParams() {
  return [{ session_id: "_" }];
}

export default function Page() {
  return <FeedbackPage />;
}
