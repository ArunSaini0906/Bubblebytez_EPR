import { useEffect, useMemo, useState } from "react";
import { Download, FileText, Loader2 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { absoluteApiUrl, fetchReportCards, type ReportCardRecord } from "@/lib/api";

export default function ParentResults() {
  const [cards, setCards] = useState<ReportCardRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchReportCards()
      .then(setCards)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load report cards"))
      .finally(() => setLoading(false));
  }, []);

  const latest = cards[0];
  const subjectRows = useMemo(() => latest?.analytics?.subjectComparison || [], [latest]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Exam Results</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {latest ? `${latest.studentName}'s generated report card` : "Published report cards from the institute"}
          </p>
        </div>
        {latest && (
          <Button asChild variant="outline">
            <a href={absoluteApiUrl(latest.pdfUrl)} target="_blank" rel="noreferrer">
              <Download className="mr-2 h-4 w-4" />
              Report PDF
            </a>
          </Button>
        )}
      </div>

      {loading && (
        <Card>
          <CardContent className="p-8 text-center text-sm text-muted-foreground">
            <Loader2 className="mx-auto mb-3 h-5 w-5 animate-spin" />
            Loading report cards...
          </CardContent>
        </Card>
      )}

      {error && <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">{error}</div>}

      {!loading && !latest && (
        <Card>
          <CardContent className="p-8 text-center text-sm text-muted-foreground">
            <FileText className="mx-auto mb-3 h-5 w-5" />
            No published report card found for this parent account.
          </CardContent>
        </Card>
      )}

      {latest && (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
            {[
              ["Exam", latest.examName || "Report"],
              ["Total", `${latest.totalMarks}/${latest.maxMarks}`],
              ["Percentage", `${latest.percentage}%`],
              ["Grade", latest.grade],
              ["Rank", latest.rank || "NA"],
            ].map(([label, value]) => (
              <Card key={label}>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">{label}</p>
                  <p className="mt-1 truncate text-lg font-semibold text-foreground">{value}</p>
                </CardContent>
              </Card>
            ))}
          </div>

          <div className="space-y-3">
            {subjectRows.map((row) => (
              <Card key={row.subject}>
                <CardContent className="flex items-center justify-between gap-4 p-5">
                  <div>
                    <h3 className="font-medium text-foreground">{row.subject}</h3>
                    <p className="text-sm text-muted-foreground">
                      {row.marks}/{row.maxMarks} marks
                    </p>
                  </div>
                  <span className="text-lg font-bold text-primary">{row.percentage}%</span>
                </CardContent>
              </Card>
            ))}
          </div>

          <Card>
            <CardContent className="p-5">
              <p className="text-sm font-medium text-foreground">Teacher remarks</p>
              <p className="mt-2 text-sm text-muted-foreground">{latest.teacherRemarks || latest.analytics?.aiInsight}</p>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
