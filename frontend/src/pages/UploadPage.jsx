// // import React, { useState, useRef } from "react";
// // import axios from "axios";
// // import { useNavigate } from "react-router-dom";
// // import { Shield, Upload, Users, TrendingUp, AlertCircle } from "lucide-react";
// // import { toast } from "sonner";
// // import LoadingOverlay from "../components/LoadingOverlay";

// // const API = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

// // export default function UploadPage({ setAnalysisData }) {
// //   const [file, setFile] = useState(null);
// //   const [isDragging, setIsDragging] = useState(false);
// //   const [isAnalyzing, setIsAnalyzing] = useState(false);
// //   const [error, setError] = useState("");
// //   const [progress, setProgress] = useState(null);
// //   const navigate = useNavigate();
// //   const progressTimer = useRef(null);

// //   const handleFileChange = (e) => {
// //     const selected = e.target.files?.[0];
// //     if (selected) {
// //       if (!selected.name.toLowerCase().endsWith(".zip")) {
// //         toast.error("Please upload a ZIP file");
// //         setError("Please upload a ZIP file");
// //         return;
// //       }
// //       setFile(selected);
// //       setError("");
// //     }
// //   };

// //   const startProgressSimulator = (estimatedMsgs = 200) => {
// //     // Simple simulator: each tick increments based on estimated messages
// //     // If backend finishes earlier, we stop.
// //     setProgress(5);
// //     let p = 5;
// //     const increment = Math.max(1, Math.min(6, Math.round(600 / Math.max(50, estimatedMsgs))));
// //     progressTimer.current = setInterval(() => {
// //       p = Math.min(98, p + increment);
// //       setProgress(p);
// //       if (p >= 98) {
// //         clearInterval(progressTimer.current);
// //         progressTimer.current = null;
// //       }
// //     }, 700);
// //   };

// //   const stopProgressSimulator = () => {
// //     if (progressTimer.current) {
// //       clearInterval(progressTimer.current);
// //       progressTimer.current = null;
// //     }
// //     setProgress(null);
// //   };

// //   async function handleAnalyze() {
// //     if (!file) {
// //       toast.error("Please select a ZIP file first");
// //       return;
// //     }
// //     setIsAnalyzing(true);
// //     setError("");

// //     // We will attempt one retry in case of timeout
// //     const maxAttempts = 2;
// //     let attempt = 0;
// //     let lastErr = null;

// //     // Estimate messages count heuristically (optional): very rough; server will provide true count
// //     // We'll use a baseline of 300 for nicer progress animation on medium exports
// //     const EST_MESSAGES = 300;
// //     startProgressSimulator(EST_MESSAGES);

// //     while (attempt < maxAttempts) {
// //       attempt++;
// //       try {
// //         const fd = new FormData();
// //         fd.append("file", file);
// //         const resp = await axios.post(`${API}/api/analyze`, fd, {
// //           headers: { "Content-Type": "multipart/form-data" },
// //           timeout: 180000 // 3 minutes
// //         });

// //         stopProgressSimulator();
// //         setIsAnalyzing(false);
// //         setProgress(100);
// //         setAnalysisData(resp.data);
// //         toast.success("Analysis complete");
// //         navigate("/results");
// //         return;
// //       } catch (err) {
// //         lastErr = err;
// //         console.error(`Attempt ${attempt} failed:`, err?.message || err);
// //         // simple retry only on timeout / network error
// //         if (attempt < maxAttempts) {
// //           toast(`Analysis failed (attempt ${attempt}). Retrying...`, { type: "warning" });
// //           await new Promise(r => setTimeout(r, 1200));
// //           // continue loop to retry
// //         } else {
// //           stopProgressSimulator();
// //           setIsAnalyzing(false);
// //           const msg = err?.response?.data?.detail || err.message || "Analysis failed";
// //           setError(msg);
// //           toast.error(msg);
// //         }
// //       }
// //     }
// //   }

// //   return (
// //     <div className="max-w-6xl mx-auto py-12 px-4">
// //       <LoadingOverlay visible={isAnalyzing} mainText="Analyzing Instagram export — deep scan in progress" subText="Scanning Direct Messages, Comments, Posts, Stories and more..." progress={progress} />

// //       <div className="text-center mb-10">
// //         <div className="flex items-center justify-center mb-4">
// //           <Shield className="w-16 h-16 text-blue-600" />
// //         </div>
// //         <h1 className="text-4xl sm:text-5xl font-bold">Mental Health Risk Assessment</h1>
// //         <p className="mt-2 text-gray-600">Deep, comprehensive analysis of Instagram activity (DMs, comments, posts, stories)</p>
// //       </div>

// //       <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
// //         <div className="bg-white p-6 rounded-lg shadow">
// //           <div className="flex items-start gap-4">
// //             <AlertCircle className="w-8 h-8 text-red-500" />
// //             <div>
// //               <h3 className="font-semibold">Severity Detection</h3>
// //               <p className="text-sm text-gray-600">Identifies threats, harassment, hate speech, and intimidation.</p>
// //             </div>
// //           </div>
// //         </div>
// //         <div className="bg-white p-6 rounded-lg shadow">
// //           <div className="flex items-start gap-4">
// //             <TrendingUp className="w-8 h-8 text-orange-500" />
// //             <div>
// //               <h3 className="font-semibold">Psychological Risk</h3>
// //               <p className="text-sm text-gray-600">Assesses manipulation, gaslighting and potential mental health impact.</p>
// //             </div>
// //           </div>
// //         </div>
// //         <div className="bg-white p-6 rounded-lg shadow">
// //           <div className="flex items-start gap-4">
// //             <Users className="w-8 h-8 text-purple-600" />
// //             <div>
// //               <h3 className="font-semibold">Pattern Analysis</h3>
// //               <p className="text-sm text-gray-600">Detects repeated targeting, coordinated harassment and modern slang/coding.</p>
// //             </div>
// //           </div>
// //         </div>
// //       </div>

// //       <div className="bg-white rounded-lg shadow p-6 mb-6">
// //         <h2 className="text-2xl font-semibold">How It Works</h2>
// //         <ol className="mt-4 space-y-3 text-gray-700 list-decimal list-inside">
// //           <li><b>Request Your Data from Instagram:</b> Your Profile → 3 horizontal lines → Accounts Center → Your information and permissions → Export your information.</li>
// //           <li><b>Select JSON Format:</b> When requesting, make sure to select JSON as the format.</li>
// //           <li><b>Unzip and Upload:</b> Upload the whole ZIP file (do not open/alter). The app will examine every file and folder and analyze each activity category.</li>
// //         </ol>
// //       </div>

// //       <div className="bg-white rounded-lg shadow p-6 mb-8">
// //         <h2 className="text-xl font-semibold mb-4">Upload Instagram Data (ZIP)</h2>
// //         <div
// //           className={`border-2 border-dashed p-12 rounded-lg text-center transition ${isDragging ? "border-blue-400 bg-blue-50" : "border-gray-200"}`}
// //           onDragOver={(e)=>{ e.preventDefault(); setIsDragging(true); }}
// //           onDragLeave={(e)=>{ e.preventDefault(); setIsDragging(false); }}
// //           onDrop={(e)=>{ e.preventDefault(); setIsDragging(false); const dropped = e.dataTransfer.files[0]; if (dropped && dropped.name.toLowerCase().endsWith(".zip")) setFile(dropped); else { toast.error("Please upload a ZIP file"); setError("Please upload a ZIP file"); } }}
// //         >
// //           <Upload className="mx-auto w-16 h-16 text-gray-400 mb-3" />
// //           <p className="text-lg font-medium">{file ? file.name : "Drag & drop your ZIP file here"}</p>
// //           <p className="text-sm text-gray-500 mt-2">or</p>
// //           <div className="mt-4 flex items-center justify-center gap-4">
// //             <label className="inline-block">
// //               <input id="file" type="file" accept=".zip" onChange={handleFileChange} className="hidden" />
// //               <button type="button" className="px-4 py-2 border rounded text-sm bg-white hover:shadow" onClick={() => document.getElementById("file").click()}>Browse Files</button>
// //             </label>
// //             <button onClick={handleAnalyze} disabled={isAnalyzing} className={`px-6 py-3 rounded text-white ${isAnalyzing ? "bg-gray-400" : "bg-gradient-to-r from-blue-500 to-blue-600"}`}>
// //               {isAnalyzing ? "Analyzing..." : "Start Analysis"}
// //             </button>
// //           </div>
// //           {error && <p className="mt-4 text-sm text-red-600">{error}</p>}
// //         </div>

// //         <div className="text-center text-sm text-gray-500 mt-4">
// //           <p>Your data will be scanned deeply: DMs, comments, posts, stories and other exported content. For privacy, data is not stored on the server in this demo.</p>
// //         </div>
// //       </div>
// //     </div>
// //   );
// // }

// import React, { useState, useRef } from "react";
// import axios from "axios";
// import { useNavigate } from "react-router-dom";
// import { Shield, Upload, Users, TrendingUp, AlertCircle } from "lucide-react";
// import { toast } from "sonner";
// import LoadingOverlay from "../components/LoadingOverlay";

// const API = "http://127.0.0.1:8000"; 

// export default function UploadPage({ setAnalysisData }) {
//   const [file, setFile] = useState(null);
//   const [isDragging, setIsDragging] = useState(false);
//   const [isAnalyzing, setIsAnalyzing] = useState(false);
//   const [error, setError] = useState("");
//   const [progress, setProgress] = useState(null);
//   const navigate = useNavigate();
//   const progressTimer = useRef(null);

//   const handleFileChange = (e) => {
//     const selected = e.target.files?.[0];
//     if (selected) {
//       if (!selected.name.toLowerCase().endsWith(".zip")) {
//         toast.error("Please upload a ZIP file");
//         setError("Please upload a ZIP file");
//         return;
//       }
//       setFile(selected);
//       setError("");
//     }
//   };

//   const startProgressSimulator = (estimatedMsgs = 200) => {
//     setProgress(5);
//     let p = 5;
//     const increment = Math.max(1, Math.min(6, Math.round(600 / Math.max(50, estimatedMsgs))));
//     progressTimer.current = setInterval(() => {
//       p = Math.min(98, p + increment);
//       setProgress(p);
//       if (p >= 98) {
//         clearInterval(progressTimer.current);
//         progressTimer.current = null;
//       }
//     }, 700);
//   };

//   const stopProgressSimulator = () => {
//     if (progressTimer.current) {
//       clearInterval(progressTimer.current);
//       progressTimer.current = null;
//     }
//     setProgress(null);
//   };

//   async function handleAnalyze() {
//     if (!file) {
//       toast.error("Please select a ZIP file first");
//       return;
//     }

//     setIsAnalyzing(true);
//     setError("");

//     const maxAttempts = 2;
//     let attempt = 0;
//     let lastErr = null;

//     // Estimate message count just for animation
//     const EST_MESSAGES = 250;
//     startProgressSimulator(EST_MESSAGES);

//     while (attempt < maxAttempts) {
//       attempt++;
//       try {
//         const fd = new FormData();
//         fd.append("file", file);

//         const resp = await axios.post(`${API}/api/analyze`, fd, {
//           headers: { "Content-Type": "multipart/form-data" },
//           timeout: 0, // NO timeout
//         });

//         stopProgressSimulator();
//         setProgress(100);
//         setIsAnalyzing(false);

//         const result = resp.data;
//         if (!result || !result.summary) {
//           throw new Error("No valid analysis returned from backend");
//         }

//         toast.success("Analysis complete!");
//         setAnalysisData(result);
//         navigate("/results");
//         return;
//       } catch (err) {
//         lastErr = err;
//         console.error(`Attempt ${attempt} failed:`, err?.message || err);

//         if (attempt < maxAttempts) {
//           toast.warning(`Attempt ${attempt} failed — retrying...`);
//           await new Promise((r) => setTimeout(r, 1200));
//         } else {
//           stopProgressSimulator();
//           setIsAnalyzing(false);
//           const msg =
//             err?.response?.data?.detail ||
//             err.message ||
//             "Analysis failed — please retry or use smaller data ZIP.";
//           setError(msg);
//           toast.error(msg);
//         }
//       }
//     }
//   }

//   return (
//     <div className="max-w-6xl mx-auto py-12 px-4">
//       <LoadingOverlay
//         visible={isAnalyzing}
//         mainText="Analyzing Instagram export — deep scan in progress"
//         subText="Scanning Direct Messages, Comments, Posts, Stories and more..."
//         progress={progress}
//       />

//       {/* Header */}
//       <div className="text-center mb-10">
//         <div className="flex items-center justify-center mb-4">
//           <Shield className="w-16 h-16 text-blue-600" />
//         </div>
//         <h1 className="text-4xl sm:text-5xl font-bold">Mental Health Risk Assessment</h1>
//         <p className="mt-2 text-gray-600">
//           Deep, comprehensive analysis of Instagram activity (DMs, comments, posts, stories)
//         </p>
//       </div>

//       {/* Feature Cards */}
//       <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
//         <div className="bg-white p-6 rounded-lg shadow">
//           <div className="flex items-start gap-4">
//             <AlertCircle className="w-8 h-8 text-red-500" />
//             <div>
//               <h3 className="font-semibold">Severity Detection</h3>
//               <p className="text-sm text-gray-600">
//                 Identifies threats, harassment, hate speech, and intimidation.
//               </p>
//             </div>
//           </div>
//         </div>
//         <div className="bg-white p-6 rounded-lg shadow">
//           <div className="flex items-start gap-4">
//             <TrendingUp className="w-8 h-8 text-orange-500" />
//             <div>
//               <h3 className="font-semibold">Psychological Risk</h3>
//               <p className="text-sm text-gray-600">
//                 Assesses manipulation, gaslighting, and potential mental health impact.
//               </p>
//             </div>
//           </div>
//         </div>
//         <div className="bg-white p-6 rounded-lg shadow">
//           <div className="flex items-start gap-4">
//             <Users className="w-8 h-8 text-purple-600" />
//             <div>
//               <h3 className="font-semibold">Pattern Analysis</h3>
//               <p className="text-sm text-gray-600">
//                 Detects repeated targeting, coordinated harassment, and coded slang.
//               </p>
//             </div>
//           </div>
//         </div>
//       </div>

//       {/* Instructions */}
//       <div className="bg-white rounded-lg shadow p-6 mb-6">
//         <h2 className="text-2xl font-semibold">How It Works</h2>
//         <ol className="mt-4 space-y-3 text-gray-700 list-decimal list-inside">
//           <li>
//             <b>Request Your Data from Instagram:</b> Your Profile → 3 horizontal lines → Accounts Center → Your
//             information and permissions → Export your information.
//           </li>
//           <li>
//             <b>Select JSON Format:</b> When requesting, make sure to select JSON as the format.
//           </li>
//           <li>
//             <b>Unzip and Upload:</b> Upload the full ZIP file. The app will automatically analyze all data.
//           </li>
//         </ol>
//       </div>

//       {/* Upload Section */}
//       <div className="bg-white rounded-lg shadow p-6 mb-8">
//         <h2 className="text-xl font-semibold mb-4">Upload Instagram Data (ZIP)</h2>

//         <div
//           className={`border-2 border-dashed p-12 rounded-lg text-center transition ${
//             isDragging ? "border-blue-400 bg-blue-50" : "border-gray-200"
//           }`}
//           onDragOver={(e) => {
//             e.preventDefault();
//             setIsDragging(true);
//           }}
//           onDragLeave={(e) => {
//             e.preventDefault();
//             setIsDragging(false);
//           }}
//           onDrop={(e) => {
//             e.preventDefault();
//             setIsDragging(false);
//             const dropped = e.dataTransfer.files[0];
//             if (dropped && dropped.name.toLowerCase().endsWith(".zip")) {
//               setFile(dropped);
//               toast.success(`Selected ${dropped.name}`);
//             } else {
//               toast.error("Please upload a ZIP file");
//               setError("Please upload a ZIP file");
//             }
//           }}
//         >
//           <Upload className="mx-auto w-16 h-16 text-gray-400 mb-3" />
//           <p className="text-lg font-medium">{file ? file.name : "Drag & drop your ZIP file here"}</p>
//           <p className="text-sm text-gray-500 mt-2">or</p>
//           <div className="mt-4 flex items-center justify-center gap-4">
//             <label className="inline-block">
//               <input
//                 id="file"
//                 type="file"
//                 accept=".zip"
//                 onChange={handleFileChange}
//                 className="hidden"
//               />
//               <button
//                 type="button"
//                 className="px-4 py-2 border rounded text-sm bg-white hover:shadow"
//                 onClick={() => document.getElementById("file").click()}
//               >
//                 Browse Files
//               </button>
//             </label>
//             <button
//               onClick={handleAnalyze}
//               disabled={isAnalyzing}
//               className={`px-6 py-3 rounded text-white ${
//                 isAnalyzing ? "bg-gray-400" : "bg-gradient-to-r from-blue-500 to-blue-600"
//               }`}
//             >
//               {isAnalyzing ? "Analyzing..." : "Start Analysis"}
//             </button>
//           </div>
//           {error && <p className="mt-4 text-sm text-red-600">{error}</p>}
//         </div>

//         <div className="text-center text-sm text-gray-500 mt-4">
//           <p>
//             Your data will be deeply scanned across messages, comments, posts, stories, and other
//             activity — data is processed securely and not stored.
//           </p>
//         </div>
//       </div>
//     </div>
//   );
// }


// src/pages/UploadPage.jsx
import React, { useState, useRef, useEffect } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import { Shield, Upload } from "lucide-react";
import { toast } from "sonner";
import LoadingOverlay from "../components/LoadingOverlay";

const API = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";
const POLL_INTERVAL_MS = 2000;

export default function UploadPage({ setAnalysisData }) {
  const [file, setFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [jobId, setJobId] = useState(null);
  const [statusInfo, setStatusInfo] = useState(null);
  const [partial, setPartial] = useState(null);
  const navigate = useNavigate();
  const pollRef = useRef(null);

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (selected) {
      if (!selected.name.toLowerCase().endsWith(".zip")) {
        toast.error("Please upload a ZIP file");
        return;
      }
      setFile(selected);
    }
  };

  const uploadFile = async () => {
    if (!file) { toast.error("Select a ZIP file"); return; }
    setIsUploading(true);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const resp = await axios.post(`${API}/api/analyze`, fd, { headers: { "Content-Type": "multipart/form-data" }, timeout: 0 });
      const id = resp.data.job_id;
      setJobId(id);
      toast(`Job started: ${id}`, { type: "info" });
      startPolling(id);
    } catch (err) {
      console.error(err);
      toast.error(err?.response?.data?.detail || err.message || "Upload failed");
      setIsUploading(false);
    }
  };

  const fetchPartial = async (id) => {
    try {
      const resp = await axios.get(`${API}/api/partial/${id}`, { timeout: 15000 });
      setStatusInfo(resp.data);
      if (resp.data?.result_partial) setPartial(resp.data.result_partial);
    } catch (err) {
      // ignore intermittent errors
      console.debug("Partial fetch error", err?.message || err);
    }
  };

  const fetchStatus = async (id) => {
    try {
      const s = await axios.get(`${API}/api/status/${id}`, { timeout: 15000 });
      setStatusInfo(s.data);
      if (s.data.has_result) {
        stopPolling();
        // fetch final result
        const r = await axios.get(`${API}/api/result/${id}`, { timeout: 60000 });
        setAnalysisData(r.data);
        toast.success("Analysis ready");
        navigate("/results");
      } else {
        // also fetch partial results for UI
        await fetchPartial(id);
      }
    } catch (err) {
      console.debug("Status poll error", err?.message || err);
    }
  };

  const startPolling = (id) => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(() => fetchStatus(id), POLL_INTERVAL_MS);
    // immediate first
    fetchStatus(id);
  };

  const stopPolling = () => {
    if (pollRef.current) { clearInterval(pollRef.current); pollRef.current = null; }
    setIsUploading(false);
  };

  useEffect(() => {
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, []);

  return (
    <div className="max-w-6xl mx-auto py-12 px-4">
      <LoadingOverlay visible={isUploading} mainText={statusInfo?.message || "Analyzing — this may take a while"} subText={`Progress: ${statusInfo?.progress || 0}%`} />

      <div className="text-center mb-6">
        <Shield className="mx-auto w-16 h-16 text-blue-600" />
        <h1 className="text-3xl font-bold">Mental Health Risk Assessment</h1>
      </div>

      <div className={`border-2 border-dashed p-12 rounded-lg text-center ${isDragging ? "border-blue-400 bg-blue-50" : "border-gray-200"}`}
           onDragOver={(e)=>{ e.preventDefault(); setIsDragging(true); }}
           onDragLeave={(e)=>{ e.preventDefault(); setIsDragging(false); }}
           onDrop={(e)=>{ e.preventDefault(); setIsDragging(false); const dropped = e.dataTransfer.files[0]; if (dropped && dropped.name.toLowerCase().endsWith(".zip")) setFile(dropped); else { toast.error("Please upload a ZIP file"); } }}>
        <Upload className="mx-auto w-16 h-16 text-gray-400 mb-3" />
        <p className="text-lg font-medium">{file ? file.name : "Drag & drop your ZIP file here"}</p>
        <p className="mt-2 text-sm text-gray-500">or</p>
        <div className="mt-4 flex items-center justify-center gap-4">
          <label>
            <input id="file" type="file" accept=".zip" onChange={handleFileChange} className="hidden" />
            <button type="button" className="px-4 py-2 border rounded text-sm bg-white hover:shadow" onClick={() => document.getElementById("file").click()}>Browse Files</button>
          </label>
          <button onClick={uploadFile} disabled={isUploading} className={`px-6 py-3 rounded text-white ${isUploading ? "bg-gray-400" : "bg-gradient-to-r from-blue-500 to-blue-600"}`}>
            {isUploading ? "Uploading..." : "Start Analysis"}
          </button>
        </div>
        {statusInfo && <p className="mt-4 text-sm text-gray-600">Status: {statusInfo.message} — {statusInfo.progress}%</p>}
      </div>

      {/* Show partial results preview */}
      {partial && (
        <div className="mt-6 bg-white p-4 rounded shadow">
          <h3 className="font-semibold mb-2">Partial Results Preview</h3>
          {partial.slice(0,5).map((c, idx) => (
            <div key={idx} className="mb-3 border-b pb-2">
              <div className="font-medium">{c.participant}</div>
              <div className="text-sm text-gray-600">Risk: {c.risk_level} • Messages: {c.message_count}</div>
            </div>
          ))}
          <div className="text-sm text-gray-500">Final report will include full details once analysis completes.</div>
        </div>
      )}
    </div>
  );
}
