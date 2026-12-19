import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { AuditRuleEvaluation, AuditRuleResult, AuditRuleStatus } from "@/lib/api";

function StatusBadge({ status }: { status: AuditRuleStatus }) {
  if (status === "GREEN") {
    return <Badge variant="success">Conforme</Badge>;
  }
  if (status === "AMBER") {
    return <Badge variant="warning">À vérifier</Badge>;
  }
  return <Badge variant="danger">Non conforme</Badge>;
}

function RuleSection({
  title,
  subtitle,
  rules,
}: {
  title: string;
  subtitle: string;
  rules: AuditRuleResult[];
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{title}</CardTitle>
        <CardDescription>{subtitle}</CardDescription>
      </CardHeader>
      <CardContent className="divide-y divide-slate-100 p-0">
        {rules.map((rule) => (
          <div key={rule.rule_id} className="space-y-1.5 px-6 py-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-sm font-semibold text-slate-900">{rule.label_fr}</p>
                <p className="text-xs text-slate-500">{rule.legal_basis}</p>
              </div>
              <StatusBadge status={rule.status} />
            </div>
            <p className="text-sm text-slate-700">{rule.explanation_fr}</p>
            {rule.recommendation_fr && rule.status !== "GREEN" && (
              <p className="text-xs font-medium text-slate-600">
                Recommandation : {rule.recommendation_fr}
              </p>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export function AuditScorecard({ evaluation }: { evaluation: AuditRuleEvaluation }) {
  const rules2027 = evaluation.rules.filter((r) => r.category === "MENTIONS_2027");
  const rulesB2B = evaluation.rules.filter((r) => r.category === "MENTIONS_B2B");
  const clampedScore = Math.max(0, Math.min(100, evaluation.overall_score));
  const radius = 22;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clampedScore / 100) * circumference;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardContent className="flex items-center justify-between gap-3 pt-6">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Indice de préparation
              </p>
              <p className="tabular-nums mt-1 text-3xl font-bold text-blue-800">
                {evaluation.overall_score}/100
              </p>
            </div>
            <svg
              width="56"
              height="56"
              viewBox="0 0 56 56"
              className="-rotate-90 shrink-0"
              aria-hidden="true"
            >
              <circle
                cx="28"
                cy="28"
                r={radius}
                fill="none"
                stroke="#e2e8f0"
                strokeWidth="5"
              />
              <circle
                cx="28"
                cy="28"
                r={radius}
                fill="none"
                stroke="#1d4ed8"
                strokeWidth="5"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
              />
            </svg>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Conformes</p>
            <p className="tabular-nums mt-1 text-3xl font-bold text-emerald-700">
              {evaluation.green_count}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              À vérifier
            </p>
            <p className="tabular-nums mt-1 text-3xl font-bold text-amber-700">
              {evaluation.amber_count}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Non conformes
            </p>
            <p className="tabular-nums mt-1 text-3xl font-bold text-red-700">
              {evaluation.red_count}
            </p>
          </CardContent>
        </Card>
      </div>

      <RuleSection
        title="4 nouvelles mentions — réforme 2027"
        subtitle="Mentions obligatoires issues de l'article 242 nonies A du CGI et du décret 2022-1299."
        rules={rules2027}
      />

      <RuleSection
        title="Mentions B2B obligatoires"
        subtitle="Mentions usuelles du Code de commerce (Art. L441-9) et du CGI."
        rules={rulesB2B}
      />
    </div>
  );
}
