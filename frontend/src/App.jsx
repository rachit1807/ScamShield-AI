import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import { Layout, NotFound } from "./components/Layout";
import { AuthPage, Privacy, Profile } from "./pages/Account";
import { Library, Quiz } from "./pages/Awareness";
import { Admin, Trending } from "./pages/Community";
import Home from "./pages/Home";

const Analyzer = lazy(() => import("./pages/Analyzer"));
const Dashboard = lazy(() =>
  import("./pages/Workspace").then((page) => ({ default: page.Dashboard })),
);
const History = lazy(() => import("./pages/Workspace").then((page) => ({ default: page.History })));
const HistoryDetail = lazy(() =>
  import("./pages/Workspace").then((page) => ({ default: page.HistoryDetail })),
);
const MemberLayout = lazy(() =>
  import("./pages/Workspace").then((page) => ({ default: page.MemberLayout })),
);

export default function App() {
  return (
    <Suspense
      fallback={
        <div className="shell page" role="status">
          Loading page…
        </div>
      }
    >
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="analyze" element={<Analyzer />} />
          <Route path="trending" element={<Trending />} />
          <Route path="library" element={<Library />} />
          <Route path="quiz" element={<Quiz />} />
          <Route path="privacy" element={<Privacy />} />
          <Route path="login" element={<AuthPage key="login" mode="login" />} />
          <Route path="register" element={<AuthPage key="register" mode="register" />} />
          <Route element={<MemberLayout />}>
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="history" element={<History />} />
            <Route path="history/:id" element={<HistoryDetail />} />
            <Route path="profile" element={<Profile />} />
            <Route path="admin" element={<Admin />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
