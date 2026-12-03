import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Show } from "@clerk/react";
import { Toaster } from "@/components/ui/sonner";
import ClerkAuthProvider from "@/components/auth/ClerkAuthProvider";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import Home from "@/pages/Home";
import CategoryPage from "@/pages/CategoryPage";
import ArticlePage from "@/pages/ArticlePage";
import AboutPage from "@/pages/AboutPage";
import SearchPage from "@/pages/SearchPage";
import DraftPreview from "@/pages/DraftPreview";
import AdminPage from "@/pages/AdminPage";
import { SignInPage, SignUpPage } from "@/pages/AuthPages";
import { CATEGORIES } from "@/constants/site";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <ClerkAuthProvider>
          <Header />
          <Routes>
            <Route path="/" element={<Home />} />
            {CATEGORIES.map((c) => <Route key={c.slug} path={c.path} element={<CategoryPage slug={c.slug} />} />)}
            <Route path="/post/:slug" element={<ArticlePage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/search" element={<SearchPage />} />
            <Route path="/admin" element={<><Show when="signed-in"><AdminPage /></Show><Show when="signed-out"><Navigate to="/sign-in" replace /></Show></>} />
            <Route path="/admin/preview/:id" element={<><Show when="signed-in"><DraftPreview /></Show><Show when="signed-out"><Navigate to="/sign-in" replace /></Show></>} />
            <Route path="/sign-in/*" element={<SignInPage />} />
            <Route path="/sign-up/*" element={<SignUpPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <Footer />
          <Toaster position="bottom-center" />
        </ClerkAuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
