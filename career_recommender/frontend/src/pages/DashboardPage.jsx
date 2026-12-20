import { useEffect, useMemo, useState } from "react";
import client, { getApiErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { DashboardSkeleton } from "../components/skeletons/PageSkeleton";
import ScrollToTopButton from "../components/ScrollToTopButton";
import CareerOverview from "../components/dashboard/CareerOverview";
import CareerStatistics from "../components/dashboard/CareerStatistics";
import AiCareerInsights from "../components/dashboard/AiCareerInsights";
import { SkillModal } from "../components/dashboard/SkillDna";
import SkillFamilies from "../components/dashboard/SkillFamilies";
import QuickWinsPanel from "../components/dashboard/QuickWins";
import MarketDemand from "../components/dashboard/MarketDemand";
import WeeklyLearningGoal from "../components/dashboard/WeeklyLearningGoal";
import LearningRecommendations from "../components/dashboard/LearningRecommendations";
import SmartRecommendations from "../components/dashboard/SmartRecommendations";
import RecentActivity from "../components/dashboard/RecentActivity";
import AchievementBadges from "../components/dashboard/AchievementBadges";
import DashboardFilters from "../components/dashboard/DashboardFilters";
import ExportOptions from "../components/dashboard/ExportOptions";
import ProgressTracker from "../components/dashboard/ProgressTracker";
import JourneySnapshot from "../components/dashboard/JourneySnapshot";
import { EmptyState } from "../components/dashboard/shared";
import { buildDashboardModel, DEFAULT_FILTERS } from "../components/dashboard/model";

// Dashboard data does not change second to second: keep it for a minute so a
// route change or a back button does not pay for it again.
const DASHBOARD_CACHE_TTL_MS = 60 * 1000;
const dashboardCache = new Map();
function cachedGet(url) {
  const hit = dashboardCache.get(url);
  if (hit && Date.now() - hit.at < DASHBOARD_CACHE_TTL_MS) {
    return Promise.resolve(hit.response);
  }
  return client.get(url).then((response) => {
    dashboardCache.set(url, { at: Date.now(), response });
    return response;
  });
}

export default function DashboardPage({ view = "dashboard" }) {
  const { user } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [profile, setProfile] = useState(null);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [expandedFamilies, setExpandedFamilies] = useState({});
  const [skillDetail, setSkillDetail] = useState(null);
  const [roadmapProgress, setRoadmapProgress] = useState(null);

  const profileFilters = profile ? {
    targetRole: profile.desired_role || DEFAULT_FILTERS.targetRole,
    experienceLevel: profile.experience_level
      ? profile.experience_level.charAt(0).toUpperCase() + profile.experience_level.slice(1).toLowerCase()
      : DEFAULT_FILTERS.experienceLevel,
    industry: profile.domain
      ? profile.domain.charAt(0).toUpperCase() + profile.domain.slice(1).toLowerCase()
      : DEFAULT_FILTERS.industry,
    skillCategory: DEFAULT_FILTERS.skillCategory,
    location: profile.location
      ? profile.location.charAt(0).toUpperCase() + profile.location.slice(1).toLowerCase()
      : DEFAULT_FILTERS.location,
  } : DEFAULT_FILTERS;

  useEffect(() => {
    let alive = true;

    // The page paints as soon as the dashboard data is in. The profile and the
    // roadmap progress fill in behind it instead of holding the whole page back.
    const load = async () => {
      setLoading(true);
      try {
        const dashboardRes = await cachedGet("/dashboard/skills");
        if (!alive) return;
        setDashboard(dashboardRes.data);
      } catch (error) {
        if (alive) setMessage(getApiErrorMessage(error, "Unable to load dashboard."));
      } finally {
        if (alive) setLoading(false);
      }

      const [profileRes, roadmapRes] = await Promise.allSettled([
        cachedGet("/profile/view"),
        cachedGet("/roadmap/progress"),
      ]);
      if (!alive) return;

      if (profileRes.status === "fulfilled" && profileRes.value.data) {
        const profile = profileRes.value.data;
        setProfile(profile);
        const capitalize = (str) => {
          if (!str) return "";
          return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase();
        };
        setFilters((prev) => ({
          ...prev,
          targetRole: profile.desired_role || "All roles",
          experienceLevel: capitalize(profile.experience_level) || "All levels",
          industry: profile.domain || "All industries",
          location: capitalize(profile.location) || "All locations",
        }));
      }

      if (roadmapRes.status === "fulfilled") {
        setRoadmapProgress(roadmapRes.value.data);
      }
    };

    load();
    return () => {
      alive = false;
    };
  }, []);

  const model = useMemo(() => buildDashboardModel(dashboard, filters), [dashboard, filters]);

  useEffect(() => {
    if (model.familyGaps[0]?.family && Object.keys(expandedFamilies).length === 0) {
      setExpandedFamilies({ [model.familyGaps[0].family]: true });
    }
  }, [model.familyGaps, expandedFamilies]);

  if (loading) {
    return <DashboardSkeleton />;
  }

  const toggleFamily = (family) => {
    setExpandedFamilies((current) => ({ ...current, [family]: !current[family] }));
  };

  if (view === "skill-gap") {
    return (
      <div className="dashboard-page">
        {message && <div className="dashboard-message">{message}</div>}
        <header className="dashboard-page-intro">
          <div>
            <span>SKILL GAP ANALYSIS</span>
            <h1>Build the skills your target roles need</h1>
            <p>See how your current strengths compare with the skills requested in matching listings.</p>
          </div>
          <div className="dashboard-listing-count">
            <strong>{dashboard?.analyzed_listing_count || 0}</strong>
            <span>matching listings analyzed</span>
          </div>
        </header>
        <div className="dashboard-top-actions">
          <DashboardFilters filters={filters} onChange={setFilters} onReset={profileFilters} model={model} skillGapOnly />
        </div>
        {dashboard ? (
          <>
          <section className="dashboard-card dashboard-profile-context dashboard-skill-gap-context mb-4">
            <div className="dashboard-section-heading compact">
              <span>Your profile context</span>
              <span className="dashboard-muted">Used for this analysis</span>
            </div>
            <div className="dashboard-profile-context-grid">
              <div>
                <small>Name</small>
                <strong>{user?.full_name || user?.email?.split("@")[0] || "Career profile"}</strong>
              </div>
              <div>
                <small>Target role</small>
                <strong>{profile?.desired_role || "Not set"}</strong>
              </div>
              <div>
                <small>Experience</small>
                <strong>{profile?.experience_level || "Not set"}{profile?.years_of_experience ? ` · ${profile.years_of_experience} yrs` : ""}</strong>
              </div>
              <div>
                <small>Location</small>
                <strong>{profile?.location || "Not set"}</strong>
              </div>
            </div>
            <div className="dashboard-profile-skills">
              <small>Current skills</small>
              <div>
                {(profile?.skills || []).length ? profile.skills.slice(0, 12).map((skill) => (
                  <span key={skill} className="dashboard-chip dashboard-gene-matched">{skill}</span>
                )) : <span className="dashboard-muted">Add skills to improve this analysis.</span>}
              </div>
            </div>
          </section>
          <p className="dashboard-card dashboard-skill-gap-note mb-4 text-sm leading-6 text-slate-600">
            This analysis uses your profile and {dashboard.analyzed_listing_count || 0} top matching job listings
            {profile?.desired_role ? ` for ${profile.desired_role}` : ""}
            {profile?.location ? ` in ${profile.location}` : ""}. Skill signal counts reflect this result set, not the whole job market.
          </p>
          <div className="dashboard-main-grid dashboard-skill-gap-grid">
            <div className="dashboard-main-column">
              <SkillFamilies families={model.familyGaps} expandedFamilies={expandedFamilies} skillEvidence={dashboard.skill_evidence} onToggleFamily={toggleFamily} onOpenSkill={setSkillDetail} />
            </div>
            <aside className="dashboard-side-column">
              <QuickWinsPanel quickWins={model.quickWins} skillEvidence={dashboard.skill_evidence} onOpenSkill={setSkillDetail} />
              <LearningRecommendations model={model} />
            </aside>
          </div>
          </>
        ) : (
          <EmptyState title="Skill gap data unavailable" message="The dashboard could not load the current skill analysis. Try refreshing after the backend is running." />
        )}
        <SkillModal detail={skillDetail} onClose={() => setSkillDetail(null)} />
        <ScrollToTopButton />
      </div>
    );
  }

  return (
    <div className="dashboard-page">
      {message && <div className="dashboard-message">{message}</div>}
      <div className="dashboard-top-actions">
        <DashboardFilters filters={filters} onChange={setFilters} onReset={profileFilters} model={model} />
      </div>
      <ProgressTracker profile={profile} />
      <JourneySnapshot model={model} progress={roadmapProgress} />
      <CareerOverview model={model} />
      {dashboard ? (
        <>
          <CareerStatistics model={model} />
          <div className="dashboard-main-grid dashboard-overview-main-grid">
            <div className="dashboard-main-column">
              <AiCareerInsights model={model} />
            </div>
            <aside className="dashboard-side-column">
              <WeeklyLearningGoal model={model} />
              <SmartRecommendations model={model} />
              <RecentActivity model={model} />
              <AchievementBadges model={model} profile={profile} />
            </aside>
          </div>
        </>
      ) : (
        <EmptyState title="Dashboard data unavailable" message="The dashboard could not load the current skill analysis. Try refreshing after the backend is running." />
      )}
      <SkillModal detail={skillDetail} onClose={() => setSkillDetail(null)} />
      <ScrollToTopButton />
    </div>
  );
}
