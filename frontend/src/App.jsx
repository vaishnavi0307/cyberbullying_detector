import React, { useState } from "react";
import { Routes, Route } from "react-router-dom";
import UploadPage from "./pages/UploadPage";
import ResultsPage from "./pages/ResultsPage";

export default function App() {
  const [analysisData, setAnalysisData] = useState(null);

  return (
    <div className="min-h-screen bg-slate-50">
      <Routes>
        <Route path="/" element={<UploadPage setAnalysisData={setAnalysisData} />} />
        <Route path="/results" element={<ResultsPage analysisData={analysisData} />} />
      </Routes>
    </div>
  );
}
