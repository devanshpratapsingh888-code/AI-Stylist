import { BrowserRouter as Router, Routes, Route, Link, Navigate, useLocation } from 'react-router-dom';
import Navbar from './components/Navbar';
import StylistPage from './pages/StylistPage';
import CatalogExplorer from './pages/CatalogExplorer';
import MyWardrobe from './pages/MyWardrobe';
import UploadItem from './pages/UploadItem';
import GetRecommendations from './pages/GetRecommendations';
import SavedPage from './pages/SavedPage';
import LoginPage from './pages/LoginPage';
import { ToastProvider } from './context/ToastContext';
import { SavedLooksProvider } from './context/SavedLooksContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import RouteTransition from './components/RouteTransition';

function RequireAuth({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="page-shell py-12 text-center text-sm text-ink-muted">
        Checking session...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return children;
}

function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <SavedLooksProvider>
          <Router>
            <div className="app-canvas min-h-screen flex flex-col">
              <Navbar />

              <main className="flex-1 pb-16">
                <RouteTransition>
                  <Routes>
                    <Route path="/" element={<StylistPage />} />
                    <Route path="/stylist" element={<StylistPage />} />
                    <Route path="/login" element={<LoginPage />} />
                    <Route
                      path="/wardrobe"
                      element={
                        <RequireAuth>
                          <MyWardrobe />
                        </RequireAuth>
                      }
                    />
                    <Route
                      path="/upload"
                      element={
                        <RequireAuth>
                          <UploadItem />
                        </RequireAuth>
                      }
                    />
                    <Route
                      path="/recommend"
                      element={
                        <RequireAuth>
                          <GetRecommendations />
                        </RequireAuth>
                      }
                    />
                    <Route path="/catalog" element={<CatalogExplorer />} />
                    <Route path="/saved" element={<SavedPage />} />
                  </Routes>
                </RouteTransition>
              </main>

              <footer className="border-t border-border bg-surface py-8 text-ink-muted text-xs">
                <div className="app-container flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span className="font-serif font-semibold text-base text-ink">
                      FitSense
                    </span>
                    <span>Personal color analysis and wardrobe styling</span>
                  </div>

                  <nav aria-label="Footer" className="flex flex-wrap items-center gap-4 text-xs">
                    <Link to="/stylist" className="hover:text-ink transition-colors py-1">AI Stylist</Link>
                    <Link to="/wardrobe" className="hover:text-ink transition-colors py-1">Wardrobe</Link>
                    <Link to="/upload" className="hover:text-ink transition-colors py-1">Add Item</Link>
                    <Link to="/recommend" className="hover:text-ink transition-colors py-1">Outfit Matcher</Link>
                    <Link to="/catalog" className="hover:text-ink transition-colors py-1">Catalog</Link>
                    <Link to="/saved" className="hover:text-ink transition-colors py-1">Saved</Link>
                  </nav>
                </div>
              </footer>
            </div>
          </Router>
        </SavedLooksProvider>
      </AuthProvider>
    </ToastProvider>
  );
}

export default App;
