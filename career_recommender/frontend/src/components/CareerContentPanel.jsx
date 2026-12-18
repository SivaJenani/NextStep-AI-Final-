import React, { useEffect, useState } from "react";
import client, { getApiErrorMessage } from "../api/client";

function sourceLabel(source) {
  if (!source || source === "curated") return "";
  if (source.startsWith("Microsoft")) return "Microsoft Learn";
  if (source.startsWith("training.fru.dev")) return "fru.dev";
  if (source.startsWith("freeCodeCamp")) return "freeCodeCamp";
  return source;
}

function courseMeta(course) {
  const via = sourceLabel(course.source);
  if (!via) return course.provider;
  if (!course.provider || course.provider.toLowerCase() === via.toLowerCase()) return via;
  return `${course.provider} · via ${via}`;
}

function formatAsOf(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
  });
}

function LinkRow({ href, title, meta, tag, note }) {
  return (
    <li className="flex flex-wrap items-start justify-between gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3">
      <div className="min-w-0">
        <a
          href={href}
          target="_blank"
          rel="noreferrer"
          className="text-sm font-semibold text-slate-900 underline decoration-slate-300 underline-offset-2 hover:text-coral"
        >
          {title}
        </a>
        {meta ? <p className="mt-1 text-xs text-slate-500">{meta}</p> : null}
        {note ? <p className="mt-1 text-[11px] font-medium text-emerald-700">Matched on {note}</p> : null}
      </div>
      {tag ? <span className="muted-chip bg-slate-100 text-slate-700">{tag}</span> : null}
    </li>
  );
}

export default function CareerContentPanel({ role, domain }) {
  const [content, setContent] = useState(null);
  const [openings, setOpenings] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const target = (role || "").trim();
    if (!target) {
      setContent(null);
      setOpenings(null);
      return undefined;
    }

    let cancelled = false;
    setError("");

    (async () => {
      try {
        const [learning, live] = await Promise.all([
          client.get("/career/learning", { params: { role: target, domain: domain || "" } }),
          client.get("/jobs/live", { params: { role: target, limit: 8 } }),
        ]);
        if (cancelled) return;
        setContent(learning.data);
        setOpenings(live.data);
      } catch (requestError) {
        if (!cancelled) setError(getApiErrorMessage(requestError, "Unable to load learning content right now."));
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [role, domain]);

  if (!role) return null;

  const courses = content?.courses || [];
  const certificates = content?.certificates || [];
  const jobs = openings?.jobs || [];
  const careersPages = openings?.careers_pages || [];
  const asOf = formatAsOf(openings?.as_of);
  const engine = openings?.engine || "smart";
  const engineNote =
    engine === "smart+semantic"
      ? "Ranked by smart matching (title, department, company) plus semantic similarity."
      : "Ranked by smart matching on title, department and company, with synonyms and typo tolerance.";

  return (
    <section className="grid gap-6 lg:grid-cols-2 print:block">
      <div className="rounded-[28px] border border-slate-200 bg-white p-6 shadow-[0_18px_40px_rgba(17,17,17,0.06)] print:border-0 print:shadow-none print:p-0">
        <p className="font-mono text-xs uppercase tracking-[0.25em] text-coral">Free Learning Path</p>
        <h3 className="mt-2 text-xl font-bold text-slate-950">Courses and certificates for {role}</h3>
        {error ? <p className="mt-3 text-sm font-semibold text-rose-600">{error}</p> : null}
        {courses.length ? (
          <ul className="mt-4 space-y-2">
            {courses.map((course) => (
              <LinkRow key={`course-${course.url}`} href={course.url} title={course.name} meta={courseMeta(course)} tag="Free" />
            ))}
          </ul>
        ) : (
          <p className="mt-4 text-sm text-slate-500">Course list loads with the roadmap.</p>
        )}
        {certificates.length ? (
          <>
            <p className="mt-6 text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Certificates worth having</p>
            <ul className="mt-3 space-y-2">
              {certificates.map((cert) => (
                <LinkRow key={`cert-${cert.url}`} href={cert.url} title={cert.name} meta={cert.issuer} tag="Certificate" />
              ))}
            </ul>
          </>
        ) : null}
      </div>

      <div className="rounded-[28px] border border-slate-200 bg-white p-6 shadow-[0_18px_40px_rgba(17,17,17,0.06)] print:border-0 print:shadow-none print:p-0">
        <p className="font-mono text-xs uppercase tracking-[0.25em] text-emerald-600">Companies Hiring Now</p>
        <h3 className="mt-2 text-xl font-bold text-slate-950">Live openings matching {role}</h3>
        <p className="mt-1 text-xs text-slate-500">
          {asOf ? `As of ${asOf}, from the companies' own job boards.` : "Pulled from the companies' own job boards."}
        </p>
        <p className="mt-1 text-[11px] text-slate-400">{engineNote}</p>
        {jobs.length ? (
          <ul className="mt-4 space-y-2">
            {jobs.map((job) => (
              <LinkRow
                key={`${job.company}-${job.url}`}
                href={job.url}
                title={job.title}
                meta={`${job.company} · ${job.location || "India"}`}
                note={job.matched_on?.length ? job.matched_on.join(", ") : ""}
                tag="Apply"
              />
            ))}
          </ul>
        ) : (
          <div className="mt-4 rounded-2xl border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center">
            <p className="text-sm font-semibold text-slate-700">No live openings for this role right now.</p>
            <p className="mt-1 text-xs text-slate-500">
              {openings?.scanned
                ? `We checked ${openings.scanned} open roles across ${openings.companies?.length || 0} companies just now.`
                : "The boards are checked each time this page loads."}
            </p>
          </div>
        )}

        {careersPages.length ? (
          <div className="mt-6">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Official careers pages</p>
            <p className="mt-1 text-[11px] text-slate-400">
              Big employers whose boards we cannot read. These are their own career pages, not a live count - open one and
              search this role there.
            </p>
            <ul className="mt-3 space-y-2">
              {careersPages.map((page) => (
                <LinkRow
                  key={`careers-${page.company}`}
                  href={page.url}
                  title={page.company}
                  meta={page.prefilled ? `Search pre-filled with "${role}"` : "Search this role on their careers site"}
                  tag="Careers page"
                />
              ))}
            </ul>
          </div>
        ) : null}
      </div>
    </section>
  );
}
