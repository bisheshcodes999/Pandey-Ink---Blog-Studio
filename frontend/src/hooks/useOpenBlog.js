import { useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { openBlog } from "../api/blogs";
import { useAppState } from "../context/AppContext";
import { useToast } from "../context/ToastContext";

/** Reopens a saved blog in the studio's article view (with exports),
 * from anywhere: the home page's recent list or the My Blogs page. */
export default function useOpenBlog() {
  const { showResult, setSteps } = useAppState();
  const toast = useToast();
  const navigate = useNavigate();

  return useCallback(
    async (id) => {
      try {
        const data = await openBlog(id);
        setSteps({ order: [], timings: {} });
        showResult(data.job_id, data.result, null, "saved");
        navigate("/");
        window.scrollTo({ top: 0 });
      } catch (err) {
        if (err?.response?.status === 401) return; // route guard takes over
        toast({
          tone: "error",
          title: "Couldn't open that post",
          body: err?.response?.data?.detail || err?.message || "Unknown error",
          duration: 5000,
        });
      }
    },
    [navigate, setSteps, showResult, toast]
  );
}
