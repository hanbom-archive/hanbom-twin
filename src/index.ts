export default {
  async fetch(request: Request, env: Env, _ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);
    const { pathname } = url;

    if (pathname === "/health") {
      console.log(JSON.stringify({ level: "info", event: "health_check", path: pathname }));
      return Response.json({
        ok: true,
        service: "hanbom-twin",
        domain: "twin.suwon.all.rhee.life",
        timestamp: new Date().toISOString(),
      });
    }

    if (pathname === "/api/stats") {
      console.log(JSON.stringify({ level: "info", event: "api_stats", path: pathname }));
      const reportReq = new Request(new URL("/data/suwon_master_build_report.json", url.origin));
      const reportRes = await env.ASSETS.fetch(reportReq);
      if (reportRes.ok) {
        const data = await reportRes.json();
        return Response.json(
          {
            project: "GTA: SUWON x Hanbom High School 100% BIM",
            domain: "twin.suwon.all.rhee.life",
            location: "경기도 수원시 권선구 호매실로 46-93 (탑동 614)",
            ...((typeof data === "object" && data !== null) ? data : {}),
          },
          { headers: { "Cache-Control": "public, max-age=300" } }
        );
      }
      return Response.json({ ok: true, project: "hanbom-twin" });
    }

    return env.ASSETS.fetch(request);
  },
} satisfies ExportedHandler<Env>;
