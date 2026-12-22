"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileCode2,
  Loader2,
  Plus,
  Trash2,
  Upload,
  XCircle,
} from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  ApiError,
  type FacturXInvoiceRequest,
  type FacturXLineItem,
  type FacturXStageResult,
  type FacturXValidationResponse,
  generateFacturXSpecimen,
  validateFacturXFile,
} from "@/lib/api";
import { cn } from "@/lib/utils";

const INITIAL_INVOICE: FacturXInvoiceRequest = {
  invoice_number: "FAC-2026-0042",
  issue_date: "2026-12-19",
  due_date: "2027-01-18",
  currency: "EUR",
  operation_nature: "prestation_services",
  tva_sur_debits: false,
  payment_terms: "Paiement à 30 jours fin de mois par virement bancaire.",
  late_penalty_mention: "Pénalités de retard : 3 fois le taux d'intérêt légal.",
  recovery_40_eur_mention:
    "Indemnité forfaitaire pour frais de recouvrement : 40 € (Art. L441-10 C. com.).",
  seller: {
    name: "CapConseil Expertise SAS",
    siren: "732829320",
    siret: "",
    tva_intra: "",
    address: {
      line1: "24 rue de la Paix",
      postal_code: "75002",
      city: "Paris",
      country_code: "FR",
    },
  },
  buyer: {
    name: "La Poste - Direction Achats",
    siren: "356000000",
    billing_address: {
      line1: "9 rue du Colonel Pierre Avia",
      postal_code: "75015",
      city: "Paris",
      country_code: "FR",
    },
    delivery_address: null,
  },
  lines: [
    {
      description: "Audit de préparation réforme facturation électronique 2026-2027",
      quantity: 2,
      unit_code: "DAY",
      unit_price_ht: 850,
      vat_rate: 20,
    },
  ],
};

function StageBadge({ stage }: { stage: FacturXStageResult }) {
  if (stage.status === "PASSED") {
    return <Badge variant="success">Conforme</Badge>;
  }
  if (stage.status === "FAILED") {
    return <Badge variant="danger">Échec</Badge>;
  }
  return <Badge variant="default">Non exécuté</Badge>;
}

export function FacturXClient() {
  const [activeTab, setActiveTab] = useState<string>("validate");

  // Validator state
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [validating, setValidating] = useState(false);
  const [validatedFilename, setValidatedFilename] = useState<string | null>(null);
  const [validationResult, setValidationResult] = useState<FacturXValidationResponse | null>(
    null
  );
  const [validateError, setValidateError] = useState<string | null>(null);

  // Generator state
  const [form, setForm] = useState<FacturXInvoiceRequest>(INITIAL_INVOICE);
  const [hasDeliveryAddress, setHasDeliveryAddress] = useState(false);
  const [deliveryAddress, setDeliveryAddress] = useState({
    line1: "12 avenue Jean Jaurès",
    postal_code: "69007",
    city: "Lyon",
    country_code: "FR",
  });
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const [generatedFile, setGeneratedFile] = useState<{ blob: Blob; filename: string } | null>(
    null
  );

  const runValidation = useCallback(async (file: File) => {
    setValidateError(null);
    setValidationResult(null);
    setValidatedFilename(file.name);

    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".xml")) {
      setValidateError(
        "Format non pris en charge. Veuillez déposer un fichier Factur-X (.pdf) ou XML CII (.xml)."
      );
      return;
    }

    setValidating(true);
    try {
      const res = await validateFacturXFile(file);
      setValidationResult(res);
    } catch (err) {
      setValidateError(
        err instanceof ApiError && err.message.trim()
          ? err.message
          : "Impossible de joindre le serveur de validation Factur-X. Vérifiez votre connexion et réessayez dans quelques instants."
      );
    } finally {
      setValidating(false);
    }
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files?.[0];
      if (file) void runValidation(file);
    },
    [runValidation]
  );

  const totals = useMemo(() => {
    let ht = 0;
    let tva = 0;
    for (const line of form.lines) {
      const lineHt = (Number(line.quantity) || 0) * (Number(line.unit_price_ht) || 0);
      const lineTva = lineHt * ((Number(line.vat_rate) || 0) / 100);
      ht += lineHt;
      tva += lineTva;
    }
    const fmt = new Intl.NumberFormat("fr-FR", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    return {
      ht: fmt.format(ht),
      tva: fmt.format(tva),
      ttc: fmt.format(ht + tva),
    };
  }, [form.lines]);

  const updateLine = (index: number, patch: Partial<FacturXLineItem>) => {
    setForm((prev) => ({
      ...prev,
      lines: prev.lines.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const addLine = () => {
    setForm((prev) => ({
      ...prev,
      lines: [
        ...prev.lines,
        {
          description: "Prestation complémentaire",
          quantity: 1,
          unit_code: "C62",
          unit_price_ht: 250,
          vat_rate: 20,
        },
      ],
    }));
  };

  const removeLine = (index: number) => {
    setForm((prev) => ({
      ...prev,
      lines: prev.lines.length > 1 ? prev.lines.filter((_, idx) => idx !== index) : prev.lines,
    }));
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerateError(null);
    setGenerating(true);

    const payload: FacturXInvoiceRequest = {
      ...form,
      seller: {
        ...form.seller,
        siret: form.seller.siret?.trim() ? form.seller.siret.trim() : null,
        tva_intra: form.seller.tva_intra?.trim() ? form.seller.tva_intra.trim() : null,
      },
      buyer: {
        ...form.buyer,
        delivery_address: hasDeliveryAddress ? deliveryAddress : null,
      },
    };

    try {
      const result = await generateFacturXSpecimen(payload);
      setGeneratedFile(result);

      const url = URL.createObjectURL(result.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = result.filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setGenerateError(
        err instanceof ApiError && err.message.trim()
          ? err.message
          : "Impossible de joindre le serveur de génération Factur-X. Vérifiez votre connexion et réessayez dans quelques instants."
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleVerifyGeneratedSpecimen = async () => {
    if (!generatedFile) return;
    const file = new File([generatedFile.blob], generatedFile.filename, {
      type: "application/pdf",
    });
    setActiveTab("validate");
    await runValidation(file);
  };

  return (
    <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
      <div className="flex justify-center">
        <TabsList>
          <TabsTrigger value="validate">Valider un fichier Factur-X</TabsTrigger>
          <TabsTrigger value="generate">Générer un spécimen Factur-X</TabsTrigger>
        </TabsList>
      </div>

      <TabsContent value="validate" className="mt-6 space-y-6">
        <div
          onClick={() => !validating && inputRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          className={cn(
            "mx-auto flex max-w-2xl cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed bg-white px-6 py-11 text-center shadow-lg shadow-slate-900/[0.04] transition-all",
            dragging
              ? "border-blue-600 bg-blue-50/70 ring-4 ring-blue-600/10"
              : "border-slate-300 hover:border-blue-500 hover:bg-slate-50/40",
            validating && "cursor-wait opacity-80"
          )}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.xml,application/pdf,text/xml,application/xml"
            aria-label="Sélectionner un fichier Factur-X PDF ou XML"
            className="sr-only"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void runValidation(file);
              e.target.value = "";
            }}
          />

          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-blue-50 text-blue-700">
            {validating ? (
              <Loader2 className="h-6 w-6 animate-spin" aria-hidden="true" />
            ) : (
              <Upload className="h-6 w-6" aria-hidden="true" />
            )}
          </div>

          <h2 className="mt-4 text-base font-semibold text-slate-900">
            {validating
              ? "Validation Factur-X en 3 étapes en cours..."
              : "Déposez votre facture Factur-X (.pdf) ou XML CII (.xml)"}
          </h2>
          <p className="mt-1.5 text-sm text-slate-600">
            {validatedFilename
              ? `Fichier analysé : ${validatedFilename}`
              : "PDF/A-3 jusqu'à 10 Mo ou XML CII jusqu'à 2 Mo · Purge automatique sous 24h"}
          </p>

          <Button
            type="button"
            variant="primary"
            className="mt-5"
            disabled={validating}
            onClick={(e) => {
              e.stopPropagation();
              if (!validating) inputRef.current?.click();
            }}
          >
            <FileCode2 className="h-4 w-4" aria-hidden="true" />
            Sélectionner un fichier
          </Button>
        </div>

        {validateError && (
          <Alert variant="destructive" className="mx-auto max-w-3xl">
            <XCircle className="h-4 w-4" aria-hidden="true" />
            <AlertTitle>Validation impossible</AlertTitle>
            <AlertDescription>{validateError}</AlertDescription>
          </Alert>
        )}

        {validationResult && (
          <div className="mx-auto max-w-4xl space-y-6">
            <Alert variant={validationResult.valid ? "success" : "destructive"}>
              {validationResult.valid ? (
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              ) : (
                <XCircle className="h-4 w-4" aria-hidden="true" />
              )}
              <AlertTitle className="flex flex-wrap items-center gap-2">
                <span>
                  {validationResult.valid
                    ? "Document conforme Factur-X 1.10"
                    : "Document non conforme Factur-X"}
                </span>
                {validationResult.profile_detected && (
                  <Badge variant="default">Profil : {validationResult.profile_detected}</Badge>
                )}
              </AlertTitle>
              <AlertDescription>
                {validationResult.valid
                  ? "Les 3 étapes (conteneur PDF/A-3, schéma XSD CII D16B et règles métier EN 16931 / BR-FR-CTC) ont été validées avec succès."
                  : `${validationResult.errors.length} anomalie(s) bloquante(s) détectée(s). Consultez le détail ci-dessous pour corriger votre document.`}
              </AlertDescription>
            </Alert>

            <div className="grid gap-4 sm:grid-cols-3">
              {[
                { key: "1", stage: validationResult.stages.container },
                { key: "2", stage: validationResult.stages.xsd },
                { key: "3", stage: validationResult.stages.schematron },
              ].map(({ key, stage }) => (
                <Card key={key}>
                  <CardHeader className="pb-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Étape {key}
                      </span>
                      <StageBadge stage={stage} />
                    </div>
                    <CardTitle className="text-base">{stage.label_fr}</CardTitle>
                  </CardHeader>
                  <CardContent className="text-sm text-slate-600">{stage.detail_fr}</CardContent>
                </Card>
              ))}
            </div>

            {validationResult.errors.length > 0 && (
              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-slate-900">
                  Anomalies bloquantes ({validationResult.errors.length})
                </h3>
                {validationResult.errors.map((issue, idx) => (
                  <Card key={`${issue.rule_id}-${idx}`} className="border-red-200 bg-red-50/40">
                    <CardContent className="pt-4 text-sm">
                      <div className="flex items-center gap-2">
                        <Badge variant="danger">{issue.rule_id}</Badge>
                        <span className="font-semibold text-slate-900">{issue.message_fr}</span>
                      </div>
                      <p className="mt-2 text-slate-700">
                        <span className="font-medium">Action recommandée :</span>{" "}
                        {issue.remediation_fr}
                      </p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}

            {validationResult.warnings.length > 0 && (
              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-slate-900">
                  Points d&apos;attention ({validationResult.warnings.length})
                </h3>
                {validationResult.warnings.map((issue, idx) => (
                  <Card
                    key={`${issue.rule_id}-warn-${idx}`}
                    className="border-amber-200 bg-amber-50/40"
                  >
                    <CardContent className="pt-4 text-sm">
                      <div className="flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4 text-amber-700" aria-hidden="true" />
                        <Badge variant="warning">{issue.rule_id}</Badge>
                        <span className="font-semibold text-slate-900">{issue.message_fr}</span>
                      </div>
                      <p className="mt-2 text-slate-700">{issue.remediation_fr}</p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        )}
      </TabsContent>

      <TabsContent value="generate" className="mt-6">
        <form onSubmit={handleGenerate} className="mx-auto max-w-4xl space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Émetteur (Vendeur)</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div>
                  <label htmlFor="seller-name" className="mb-1 block font-medium text-slate-700">
                    Raison sociale
                  </label>
                  <input
                    id="seller-name"
                    name="seller_name"
                    type="text"
                    required
                    value={form.seller.name}
                    onChange={(e) =>
                      setForm({ ...form, seller: { ...form.seller, name: e.target.value } })
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label
                      htmlFor="seller-siren"
                      className="mb-1 block font-medium text-slate-700"
                    >
                      SIREN (9 chiffres)
                    </label>
                    <input
                      id="seller-siren"
                      name="seller_siren"
                      type="text"
                      required
                      maxLength={9}
                      value={form.seller.siren}
                      onChange={(e) =>
                        setForm({ ...form, seller: { ...form.seller, siren: e.target.value } })
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                    />
                  </div>
                  <div>
                    <label htmlFor="seller-tva" className="mb-1 block font-medium text-slate-700">
                      TVA intra (optionnel)
                    </label>
                    <input
                      id="seller-tva"
                      name="seller_tva_intra"
                      type="text"
                      placeholder="Auto-calculée"
                      value={form.seller.tva_intra ?? ""}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          seller: { ...form.seller, tva_intra: e.target.value },
                        })
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                    />
                  </div>
                </div>
                <div>
                  <label
                    htmlFor="seller-address-line1"
                    className="mb-1 block font-medium text-slate-700"
                  >
                    Adresse
                  </label>
                  <input
                    id="seller-address-line1"
                    name="seller_address_line1"
                    type="text"
                    required
                    value={form.seller.address.line1}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        seller: {
                          ...form.seller,
                          address: { ...form.seller.address, line1: e.target.value },
                        },
                      })
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                  />
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label
                      htmlFor="seller-postal-code"
                      className="mb-1 block font-medium text-slate-700"
                    >
                      Code postal
                    </label>
                    <input
                      id="seller-postal-code"
                      name="seller_postal_code"
                      type="text"
                      required
                      value={form.seller.address.postal_code}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          seller: {
                            ...form.seller,
                            address: { ...form.seller.address, postal_code: e.target.value },
                          },
                        })
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                    />
                  </div>
                  <div className="col-span-2">
                    <label htmlFor="seller-city" className="mb-1 block font-medium text-slate-700">
                      Ville
                    </label>
                    <input
                      id="seller-city"
                      name="seller_city"
                      type="text"
                      required
                      value={form.seller.address.city}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          seller: {
                            ...form.seller,
                            address: { ...form.seller.address, city: e.target.value },
                          },
                        })
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                    />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Destinataire (Acheteur)</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div>
                  <label htmlFor="buyer-name" className="mb-1 block font-medium text-slate-700">
                    Raison sociale
                  </label>
                  <input
                    id="buyer-name"
                    name="buyer_name"
                    type="text"
                    required
                    value={form.buyer.name}
                    onChange={(e) =>
                      setForm({ ...form, buyer: { ...form.buyer, name: e.target.value } })
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                  />
                </div>
                <div>
                  <label htmlFor="buyer-siren" className="mb-1 block font-medium text-slate-700">
                    SIREN acheteur (9 chiffres)
                  </label>
                  <input
                    id="buyer-siren"
                    name="buyer_siren"
                    type="text"
                    required
                    maxLength={9}
                    value={form.buyer.siren}
                    onChange={(e) =>
                      setForm({ ...form, buyer: { ...form.buyer, siren: e.target.value } })
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                  />
                </div>
                <div>
                  <label
                    htmlFor="buyer-billing-line1"
                    className="mb-1 block font-medium text-slate-700"
                  >
                    Adresse de facturation
                  </label>
                  <input
                    id="buyer-billing-line1"
                    name="buyer_billing_line1"
                    type="text"
                    required
                    value={form.buyer.billing_address.line1}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        buyer: {
                          ...form.buyer,
                          billing_address: {
                            ...form.buyer.billing_address,
                            line1: e.target.value,
                          },
                        },
                      })
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                  />
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label
                      htmlFor="buyer-billing-postal-code"
                      className="mb-1 block font-medium text-slate-700"
                    >
                      Code postal
                    </label>
                    <input
                      id="buyer-billing-postal-code"
                      name="buyer_billing_postal_code"
                      type="text"
                      required
                      value={form.buyer.billing_address.postal_code}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          buyer: {
                            ...form.buyer,
                            billing_address: {
                              ...form.buyer.billing_address,
                              postal_code: e.target.value,
                            },
                          },
                        })
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                    />
                  </div>
                  <div className="col-span-2">
                    <label
                      htmlFor="buyer-billing-city"
                      className="mb-1 block font-medium text-slate-700"
                    >
                      Ville
                    </label>
                    <input
                      id="buyer-billing-city"
                      name="buyer_billing_city"
                      type="text"
                      required
                      value={form.buyer.billing_address.city}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          buyer: {
                            ...form.buyer,
                            billing_address: {
                              ...form.buyer.billing_address,
                              city: e.target.value,
                            },
                          },
                        })
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                    />
                  </div>
                </div>
                <label
                  htmlFor="has-delivery-address"
                  className="flex items-center gap-2 pt-1 text-slate-700"
                >
                  <input
                    id="has-delivery-address"
                    name="has_delivery_address"
                    type="checkbox"
                    checked={hasDeliveryAddress}
                    onChange={(e) => setHasDeliveryAddress(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300"
                  />
                  Adresse de livraison distincte
                </label>
                {hasDeliveryAddress && (
                  <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <label htmlFor="delivery-line1" className="sr-only">
                      Rue de livraison
                    </label>
                    <input
                      id="delivery-line1"
                      name="delivery_line1"
                      type="text"
                      placeholder="Rue de livraison"
                      value={deliveryAddress.line1}
                      onChange={(e) =>
                        setDeliveryAddress({ ...deliveryAddress, line1: e.target.value })
                      }
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5"
                    />
                    <div className="grid grid-cols-3 gap-2">
                      <label htmlFor="delivery-postal-code" className="sr-only">
                        Code postal de livraison
                      </label>
                      <input
                        id="delivery-postal-code"
                        name="delivery_postal_code"
                        type="text"
                        placeholder="CP"
                        value={deliveryAddress.postal_code}
                        onChange={(e) =>
                          setDeliveryAddress({ ...deliveryAddress, postal_code: e.target.value })
                        }
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5"
                      />
                      <label htmlFor="delivery-city" className="sr-only">
                        Ville de livraison
                      </label>
                      <input
                        id="delivery-city"
                        name="delivery_city"
                        type="text"
                        placeholder="Ville"
                        value={deliveryAddress.city}
                        onChange={(e) =>
                          setDeliveryAddress({ ...deliveryAddress, city: e.target.value })
                        }
                        className="col-span-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5"
                      />
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Métadonnées & Mentions CGI 2027</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label htmlFor="invoice-number" className="mb-1 block font-medium text-slate-700">
                  Numéro de facture
                </label>
                <input
                  id="invoice-number"
                  name="invoice_number"
                  type="text"
                  required
                  value={form.invoice_number}
                  onChange={(e) => setForm({ ...form, invoice_number: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                />
              </div>
              <div>
                <label htmlFor="issue-date" className="mb-1 block font-medium text-slate-700">
                  Date d&apos;émission
                </label>
                <input
                  id="issue-date"
                  name="issue_date"
                  type="date"
                  required
                  value={form.issue_date}
                  onChange={(e) => setForm({ ...form, issue_date: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                />
              </div>
              <div>
                <label htmlFor="due-date" className="mb-1 block font-medium text-slate-700">
                  Date d&apos;échéance
                </label>
                <input
                  id="due-date"
                  name="due_date"
                  type="date"
                  required
                  value={form.due_date}
                  onChange={(e) => setForm({ ...form, due_date: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900"
                />
              </div>
              <div>
                <label
                  htmlFor="operation-nature"
                  className="mb-1 block font-medium text-slate-700"
                >
                  Nature de l&apos;opération
                </label>
                <select
                  id="operation-nature"
                  name="operation_nature"
                  value={form.operation_nature}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      operation_nature: e.target.value as FacturXInvoiceRequest["operation_nature"],
                    })
                  }
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900"
                >
                  <option value="prestation_services">Prestation de services</option>
                  <option value="livraison_biens">Livraison de biens</option>
                  <option value="operations_mixtes">Opérations mixtes</option>
                </select>
              </div>
              <div className="sm:col-span-2 lg:col-span-4">
                <label
                  htmlFor="tva-sur-debits"
                  className="flex items-center gap-2 text-slate-700"
                >
                  <input
                    id="tva-sur-debits"
                    name="tva_sur_debits"
                    type="checkbox"
                    checked={form.tva_sur_debits}
                    onChange={(e) => setForm({ ...form, tva_sur_debits: e.target.checked })}
                    className="h-4 w-4 rounded border-slate-300"
                  />
                  Option pour le paiement de la TVA d&apos;après les débits
                </label>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base">Lignes de facturation</CardTitle>
              <Button type="button" size="sm" variant="outline" onClick={addLine}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Ajouter une ligne
              </Button>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              {form.lines.map((line, idx) => (
                <div
                  key={idx}
                  className="grid gap-3 rounded-lg border border-slate-200 bg-slate-50/70 p-3 sm:grid-cols-12 sm:items-end"
                >
                  <div className="sm:col-span-5">
                    <label
                      htmlFor={`line-${idx}-description`}
                      className="mb-1 block text-xs font-medium text-slate-700"
                    >
                      Désignation
                    </label>
                    <input
                      id={`line-${idx}-description`}
                      name={`line_${idx}_description`}
                      type="text"
                      required
                      value={line.description}
                      onChange={(e) => updateLine(idx, { description: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5"
                    />
                  </div>
                  <div className="sm:col-span-2">
                    <label
                      htmlFor={`line-${idx}-quantity`}
                      className="mb-1 block text-xs font-medium text-slate-700"
                    >
                      Qté
                    </label>
                    <input
                      id={`line-${idx}-quantity`}
                      name={`line_${idx}_quantity`}
                      type="number"
                      min="0.01"
                      step="0.01"
                      required
                      value={line.quantity}
                      onChange={(e) => updateLine(idx, { quantity: Number(e.target.value) })}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    />
                  </div>
                  <div className="sm:col-span-2">
                    <label
                      htmlFor={`line-${idx}-unit-price`}
                      className="mb-1 block text-xs font-medium text-slate-700"
                    >
                      PU HT (€)
                    </label>
                    <input
                      id={`line-${idx}-unit-price`}
                      name={`line_${idx}_unit_price`}
                      type="number"
                      min="0"
                      step="0.01"
                      required
                      value={line.unit_price_ht}
                      onChange={(e) => updateLine(idx, { unit_price_ht: Number(e.target.value) })}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    />
                  </div>
                  <div className="sm:col-span-2">
                    <label
                      htmlFor={`line-${idx}-vat`}
                      className="mb-1 block text-xs font-medium text-slate-700"
                    >
                      TVA
                    </label>
                    <select
                      id={`line-${idx}-vat`}
                      name={`line_${idx}_vat`}
                      value={line.vat_rate}
                      onChange={(e) =>
                        updateLine(idx, {
                          vat_rate: Number(e.target.value) as FacturXLineItem["vat_rate"],
                        })
                      }
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    >
                      <option value={20}>20 %</option>
                      <option value={10}>10 %</option>
                      <option value={5.5}>5,5 %</option>
                      <option value={0}>0 %</option>
                    </select>
                  </div>
                  <div className="flex justify-end sm:col-span-1">
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      disabled={form.lines.length <= 1}
                      onClick={() => removeLine(idx)}
                      aria-label="Supprimer la ligne"
                    >
                      <Trash2 className="h-4 w-4 text-slate-500" aria-hidden="true" />
                    </Button>
                  </div>
                </div>
              ))}

              <div className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-200 pt-4">
                <div className="tabular-nums flex flex-wrap gap-6 text-sm text-slate-700">
                  <span>
                    Total HT : <strong>{totals.ht} €</strong>
                  </span>
                  <span>
                    TVA : <strong>{totals.tva} €</strong>
                  </span>
                  <span className="text-slate-900">
                    Net à payer TTC : <strong>{totals.ttc} €</strong>
                  </span>
                </div>

                <Button type="submit" variant="primary" disabled={generating}>
                  {generating ? (
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  ) : (
                    <Download className="h-4 w-4" aria-hidden="true" />
                  )}
                  {generating ? "Génération en cours..." : "Générer et télécharger le PDF/A-3"}
                </Button>
              </div>
            </CardContent>
          </Card>

          {generateError && (
            <Alert variant="destructive">
              <XCircle className="h-4 w-4" aria-hidden="true" />
              <AlertTitle>Génération impossible</AlertTitle>
              <AlertDescription>{generateError}</AlertDescription>
            </Alert>
          )}

          {generatedFile && (
            <Alert variant="success">
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              <AlertTitle>Spécimen Factur-X 1.10 généré</AlertTitle>
              <AlertDescription className="flex flex-wrap items-center justify-between gap-3">
                <span>
                  Le fichier <strong>{generatedFile.filename}</strong> (PDF/A-3 + XML EN 16931) a
                  été téléchargé.
                </span>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={handleVerifyGeneratedSpecimen}
                >
                  Vérifier ce spécimen dans le validateur
                </Button>
              </AlertDescription>
            </Alert>
          )}
        </form>
      </TabsContent>
    </Tabs>
  );
}
