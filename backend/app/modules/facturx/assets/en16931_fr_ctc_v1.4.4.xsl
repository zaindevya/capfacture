<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="2.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:svrl="http://purl.oclc.org/dsdl/svrl"
    xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
    xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
    exclude-result-prefixes="xs rsm ram">

  <xsl:output method="xml" encoding="UTF-8" indent="yes"/>

  <xsl:template match="/">
    <svrl:schematron-output title="EN 16931 + BR-FR-CTC v1.4.4" schemaVersion="1.4.4">
      <xsl:variable name="root" select="/rsm:CrossIndustryInvoice"/>
      <xsl:variable name="doc" select="$root/rsm:ExchangedDocument"/>
      <xsl:variable name="tx" select="$root/rsm:SupplyChainTradeTransaction"/>
      <xsl:variable name="agreement" select="$tx/ram:ApplicableHeaderTradeAgreement"/>
      <xsl:variable name="settlement" select="$tx/ram:ApplicableHeaderTradeSettlement"/>
      <xsl:variable name="summation" select="$settlement/ram:SpecifiedTradeSettlementHeaderMonetarySummation"/>

      <!-- BR-01: Specification identifier -->
      <xsl:if test="not(normalize-space($root/rsm:ExchangedDocumentContext/ram:GuidelineSpecifiedDocumentContextParameter/ram:ID))">
        <svrl:failed-assert id="BR-01" flag="fatal" location="ExchangedDocumentContext">
          <svrl:text>Missing specification identifier (EN 16931).</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-02: Invoice number -->
      <xsl:if test="not(normalize-space($doc/ram:ID))">
        <svrl:failed-assert id="BR-02" flag="fatal" location="ExchangedDocument">
          <svrl:text>Missing invoice number.</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-06: Seller name -->
      <xsl:if test="not(normalize-space($agreement/ram:SellerTradeParty/ram:Name))">
        <svrl:failed-assert id="BR-06" flag="fatal" location="SellerTradeParty">
          <svrl:text>Missing seller name.</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-07: Buyer name -->
      <xsl:if test="not(normalize-space($agreement/ram:BuyerTradeParty/ram:Name))">
        <svrl:failed-assert id="BR-07" flag="fatal" location="BuyerTradeParty">
          <svrl:text>Missing buyer name.</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-CO-10: Sum of line net amounts equals header LineTotalAmount -->
      <xsl:variable name="line_sum" select="sum(for $amt in $tx/ram:IncludedSupplyChainTradeLineItem/ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount return if (normalize-space($amt) castable as xs:decimal) then xs:decimal($amt) else 0)"/>
      <xsl:variable name="header_line_raw" select="normalize-space($summation/ram:LineTotalAmount)"/>
      <xsl:if test="not($header_line_raw castable as xs:decimal) or abs($line_sum - xs:decimal($header_line_raw)) gt 0.01">
        <svrl:failed-assert id="BR-CO-10" flag="fatal" location="SpecifiedTradeSettlementHeaderMonetarySummation">
          <svrl:text>Sum of line net amounts does not match header LineTotalAmount.</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-CO-15: GrandTotalAmount equals TaxBasisTotalAmount + TaxTotalAmount -->
      <xsl:variable name="basis_raw" select="normalize-space($summation/ram:TaxBasisTotalAmount)"/>
      <xsl:variable name="tax_raw" select="normalize-space($summation/ram:TaxTotalAmount[1])"/>
      <xsl:variable name="grand_raw" select="normalize-space($summation/ram:GrandTotalAmount)"/>
      <xsl:if test="not($basis_raw castable as xs:decimal) or not($tax_raw castable as xs:decimal) or not($grand_raw castable as xs:decimal) or abs(xs:decimal($grand_raw) - (xs:decimal($basis_raw) + xs:decimal($tax_raw))) gt 0.01">
        <svrl:failed-assert id="BR-CO-15" flag="fatal" location="SpecifiedTradeSettlementHeaderMonetarySummation">
          <svrl:text>GrandTotalAmount does not equal TaxBasisTotalAmount plus TaxTotalAmount.</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-S-08: Standard-rated VAT breakdown consistency -->
      <xsl:for-each select="$settlement/ram:ApplicableTradeTax[ram:CategoryCode = 'S']">
        <xsl:variable name="calc_raw" select="normalize-space(ram:CalculatedAmount)"/>
        <xsl:variable name="tax_basis_raw" select="normalize-space(ram:BasisAmount)"/>
        <xsl:variable name="rate_raw" select="normalize-space(ram:RateApplicablePercent)"/>
        <xsl:if test="not($calc_raw castable as xs:decimal) or not($tax_basis_raw castable as xs:decimal) or not($rate_raw castable as xs:decimal) or abs(xs:decimal($calc_raw) - (round(xs:decimal($tax_basis_raw) * xs:decimal($rate_raw)) div 100)) gt 0.02">
          <svrl:failed-assert id="BR-S-08" flag="fatal" location="ApplicableTradeTax">
            <svrl:text>VAT calculated amount inconsistent with basis and rate.</svrl:text>
          </svrl:failed-assert>
        </xsl:if>
      </xsl:for-each>

      <!-- BR-FR-CTC-01: Seller & Buyer 9-digit SIREN with schemeID='0002' -->
      <xsl:variable name="seller_siren" select="normalize-space($agreement/ram:SellerTradeParty/ram:SpecifiedLegalOrganization/ram:ID[@schemeID='0002'][1])"/>
      <xsl:variable name="buyer_siren" select="normalize-space($agreement/ram:BuyerTradeParty/ram:SpecifiedLegalOrganization/ram:ID[@schemeID='0002'][1])"/>
      <xsl:if test="not(matches($seller_siren, '^\d{9}$')) or not(matches($buyer_siren, '^\d{9}$'))">
        <svrl:failed-assert id="BR-FR-CTC-01" flag="fatal" location="ApplicableHeaderTradeAgreement">
          <svrl:text>Seller and buyer must carry a valid 9-digit SIREN with schemeID 0002.</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-FR-CTC-02: Mandatory French legal mentions (PMT + AAB) -->
      <xsl:variable name="has_pmt" select="exists($doc/ram:IncludedNote[ram:SubjectCode='PMT' and normalize-space(ram:Content)])"/>
      <xsl:variable name="has_aab" select="exists($doc/ram:IncludedNote[ram:SubjectCode='AAB' and normalize-space(ram:Content)])"/>
      <xsl:if test="not($has_pmt and $has_aab)">
        <svrl:failed-assert id="BR-FR-CTC-02" flag="fatal" location="ExchangedDocument">
          <svrl:text>Missing mandatory French legal mentions (payment/recovery terms or operation nature).</svrl:text>
        </svrl:failed-assert>
      </xsl:if>

      <!-- BR-FR-CTC-03: Seller French VAT ID & TaxTotalAmount consistency -->
      <xsl:variable name="seller_va" select="normalize-space($agreement/ram:SellerTradeParty/ram:SpecifiedTaxRegistration/ram:ID[@schemeID='VA'][1])"/>
      <xsl:variable name="tax_sum" select="sum(for $t in $settlement/ram:ApplicableTradeTax/ram:CalculatedAmount return if (normalize-space($t) castable as xs:decimal) then xs:decimal($t) else 0)"/>
      <xsl:if test="not(matches($seller_va, '^FR[0-9A-HJ-NP-Z]{2}\d{9}$')) or not($tax_raw castable as xs:decimal) or abs(xs:decimal($tax_raw) - $tax_sum) gt 0.01">
        <svrl:failed-assert id="BR-FR-CTC-03" flag="fatal" location="ApplicableHeaderTradeSettlement">
          <svrl:text>Seller French VAT ID invalid or TaxTotalAmount inconsistent with VAT breakdown.</svrl:text>
        </svrl:failed-assert>
      </xsl:if>
    </svrl:schematron-output>
  </xsl:template>
</xsl:stylesheet>
