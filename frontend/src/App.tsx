import { Route, Routes } from 'react-router-dom';
import DashboardPage from './pages/DashboardPage';
import UploadHistoryPage from './pages/UploadHistoryPage';

const App = () => {
  return (
    <Routes>
      <Route path="/" element={<DashboardPage />} />
      <Route path="/uploads" element={<UploadHistoryPage />} />
    </Routes>
  );
};

export default App;
