# Survival analysis: Kaplan-Meier estimates, log-rank tests and Cox models.
#
# Usage: Rscript R/03_survival_analysis.R
# Reads output/analysis_dataset.csv (written by python/01_prepare_data.py) and writes the
# result tables to output/. Time is in months since surgery. Cox models use Efron's method
# for ties and a sandwich variance clustered on the patient.

suppressPackageStartupMessages({library(survival); library(splines)})

OUT <- "output"
d <- read.csv(file.path(OUT, "analysis_dataset.csv"), stringsAsFactors = FALSE)
FI_LEVELS <- c("Non-molar", "Molar without FI", "Molar with FI")

d$pd       <- factor(d$pd_group, levels = 1:3, labels = c("4-6 mm", "7-9 mm", ">=10 mm"))
d$position <- factor(d$position, levels = 1:3, labels = c("Anterior", "Premolar", "Molar"))
d$tooth_type <- factor(d$molar, levels = 0:1, labels = c("Non-molar", "Molar"))
d$recall   <- relevel(factor(d$recall_group, levels = 1:3, labels = c("<=4 months", "6 months", ">=9 months")),
                      ref = "6 months")
for (k in c("both", "either", "consensus"))
  d[[paste0("fi_", k)]] <- factor(d[[paste0("fi_group_", k)]], levels = 0:2, labels = FI_LEVELS)
d$fi <- d$fi_both  # primary definition: recorded by both examiners

save_csv <- function(x, name) {
  write.csv(x, file.path(OUT, paste0(name, ".csv")), row.names = FALSE)
  cat("\n", name, "\n", sep = ""); print(x, digits = 4, row.names = FALSE)
}

# ---- Kaplan-Meier estimates and log-rank tests (Fig 2, Fig 3, Table 3, Table B in S1 File) ----
GROUPINGS <- c(overall = "1", probing_depth = "pd", tooth_type = "tooth_type", tooth_position = "position",
               furcation = "fi")
strip <- function(x) sub("^[^=]+=", "", x)
km <- curves <- logrank <- list()
for (g in names(GROUPINGS)) {
  form <- as.formula(paste("Surv(months, extracted) ~", GROUPINGS[[g]]))
  fit <- survfit(form, data = d)
  s <- summary(fit, times = seq(0, 150, 30), extend = TRUE)
  km[[g]] <- data.frame(grouping = g, group = if (is.null(s$strata)) "Overall" else strip(as.character(s$strata)),
                        month = s$time, n_risk = s$n.risk, survival_pct = 100 * s$surv,
                        lower_95 = 100 * s$lower, upper_95 = 100 * s$upper)
  if (g == "overall") next
  curves[[g]] <- data.frame(grouping = g, group = rep(strip(names(fit$strata)), fit$strata),
                            time = fit$time, n_risk = fit$n.risk, survival = fit$surv)
  lr <- survdiff(form, data = d)
  df <- length(lr$n) - 1
  logrank[[g]] <- data.frame(grouping = g, chisq = lr$chisq, df = df, p = pchisq(lr$chisq, df, lower.tail = FALSE))
}
save_csv(do.call(rbind, km), "km_estimates")
write.csv(do.call(rbind, curves), file.path(OUT, "km_curves.csv"), row.names = FALSE)
save_csv(do.call(rbind, logrank), "logrank")

# ---- Cox models (Table 2, Table 3, Table D in S1 File) ----
cox <- function(terms, data = d, event = "extracted") {
  f <- as.formula(paste0("Surv(months, ", event, ") ~ ", terms))
  # eval/bquote stores the formula and the data in the call, so that cox.zph can find them
  eval(bquote(coxph(.(f), data = .(data), cluster = patient_id, ties = "efron", model = TRUE)))
}
tidy <- function(fit, model) {
  s <- summary(fit); b <- s$coefficients; ci <- s$conf.int
  data.frame(model = model, term = rownames(b), coefficient = b[, "coef"], robust_se = b[, "robust se"],
             hr = ci[, "exp(coef)"], lower_95 = ci[, "lower .95"], upper_95 = ci[, "upper .95"],
             p = b[, "Pr(>|z|)"], row.names = NULL)
}
fit_stats <- function(fit, model) {
  s <- summary(fit)
  data.frame(model = model, teeth = fit$n, extractions = fit$nevent, loglik_null = fit$loglik[1],
             loglik = fit$loglik[2], aic = AIC(fit), concordance = s$concordance[[1]], concordance_se = s$concordance[[2]],
             wald_chisq = s$waldtest[["test"]], wald_df = s$waldtest[["df"]], wald_p = s$waldtest[["pvalue"]])
}
COVARIATES <- "age + female + smoking + diabetes + hypertension"
molars <- subset(d, molar == 1); molars$fi_present <- as.integer(molars$fi == "Molar with FI")
models <- list(
  "Model 1"                                  = cox("pd + molar + age + female"),
  "Model 2"                                  = cox(paste("pd + molar +", COVARIATES)),
  "Model 2, continuous probing depth"        = cox(paste("probing_depth_mm + molar +", COVARIATES)),
  "Model 2, molars subdivided by FI"         = cox(paste("pd + fi +", COVARIATES)),
  "Model 2 covariates, molars only"          = cox(paste("pd + fi_present +", COVARIATES), molars),
  "Model 2, tooth position in 3 categories"  = cox(paste("pd + position +", COVARIATES)),
  "Model 2, posterior teeth only"            = cox(paste("pd + molar +", COVARIATES), subset(d, position != "Anterior")))
save_csv(do.call(rbind, Map(tidy, models, names(models))), "cox_models")
save_csv(do.call(rbind, Map(fit_stats, models, names(models))), "cox_fit_statistics")

# ---- unadjusted estimates, each variable entered separately (Table 2) ----
single <- c("pd", "probing_depth_mm", "molar", "age", "female", "smoking", "diabetes", "hypertension")
save_csv(do.call(rbind, lapply(single, function(v) tidy(cox(v), "Unadjusted"))), "unadjusted_models")

# ---- linearity of probing depth: robust Wald test on the nonlinear spline terms ----
wald <- function(fit, i) {
  b <- coef(fit)[i]; w <- drop(t(b) %*% solve(vcov(fit)[i, i, drop = FALSE]) %*% b)
  data.frame(chisq = w, df = length(i), p = pchisq(w, length(i), lower.tail = FALSE))
}
spline <- cox(paste("ns(probing_depth_mm, 3) + molar +", COVARIATES))
save_csv(wald(spline, grep("^ns\\(", names(coef(spline)))[-1]), "linearity_test")

# ---- proportional hazards: scaled Schoenfeld residuals (Table C in S1 File) ----
ph <- lapply(names(models)[2:4], function(m) {
  z <- cox.zph(models[[m]], transform = "km")$table
  data.frame(model = m, term = rownames(z), z, row.names = NULL)
})
save_csv(do.call(rbind, ph), "proportional_hazards_tests")

# ---- sensitivity analyses (Table A in S1 File) ----
set.seed(20260726)
one_tooth <- do.call(rbind, lapply(split(d, d$patient_id), function(x) x[sample(nrow(x), 1), ]))
main <- paste("pd + molar +", COVARIATES)
sensitivity <- list(
  "Primary analysis"                                    = models[["Model 2"]],
  "One randomly selected tooth per patient"             = cox(main, one_tooth),
  "Extraction for periodontal reasons as the outcome"   = cox(main, event = "extracted_periodontal"),
  "Supportive periodontal care interval added"           = cox(paste(main, "+ recall")))
rows <- do.call(rbind, Map(tidy, sensitivity, names(sensitivity)))
rows$teeth <- sapply(rows$model, function(m) sensitivity[[m]]$n)
rows$extractions <- sapply(rows$model, function(m) sensitivity[[m]]$nevent)
save_csv(rows[rows$term %in% c("pd>=10 mm", "molar"), ], "sensitivity_analyses")

# ---- alternative definitions of furcation involvement (Table E in S1 File) ----
fi_rows <- lapply(c("both", "either", "consensus"), function(k) {
  x <- d; x$fi <- x[[paste0("fi_", k)]]
  m <- subset(x, molar == 1); m$fi_present <- as.integer(m$fi == "Molar with FI")
  r <- rbind(tidy(cox(paste("pd + fi_present +", COVARIATES), m), "Molars only"),
             tidy(cox(paste("pd + fi +", COVARIATES), x), "All teeth"))
  data.frame(definition = k, molars_with_fi = sum(m$fi_present), extracted_with_fi = sum(m$extracted[m$fi_present == 1]),
             extracted_without_fi = sum(m$extracted[m$fi_present == 0]), r[grepl("^fi", r$term), ])
})
save_csv(do.call(rbind, fi_rows), "furcation_definitions")

capture.output(sessionInfo(), file = file.path(OUT, "R_session_info.txt"))
