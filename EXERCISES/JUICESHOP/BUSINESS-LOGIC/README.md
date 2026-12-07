# Juice Shop business logic and role enforcement

[Exercise library](../../README.md)

## Purpose and preparation

Start the private lab service using the [Juice Shop setup](../README.md).
Complete [DevTools and web proxy](../../WEB-PROXY/README.md) first. Use disposable
accounts and lab-only data; no real payment or external target is needed.
Record the installed image version/digest and consult its Score Board and
[official companion guide](https://pwning.owasp-juice.shop/).

The challenge names below come from the course. Availability and exact request
formats depend on the installed Juice Shop version. Verify them before the
lesson; record a version mismatch instead of assuming an old payload must work.

## Tasks

1. **Deluxe Fraud:** inspect the normal membership/payment flow with an exercise
   account. Identify the request carrying the payment decision. In a scoped
   proxy replay, change only that decision and compare status, response and
   actual account state. Explain which server-side invariant should be enforced.
2. **Payback Time:** capture a normal basket update/checkout. Test whether the
   server validates an out-of-range or negative quantity. Record the final
   basket/order calculation, not just a successful HTTP status. Keep the test
   inside this disposable lab instance.
3. **Admin Registration:** compare the registration form with its API request.
   Investigate whether a user-supplied role attribute is accepted, ignored or
   rejected. Verify resulting privileges through a protected operation using
   your disposable account; a response echoing `admin` alone proves nothing.
4. For each task, save one normal request and one changed request. Explain
   authentication, authorization and business-rule validation separately.
5. Confirm the installed challenge's completion indicator if available, then
   describe a server-side fix and a regression test with allowed/denied inputs.
   A WAF signature alone is not a demonstrated repair of application logic.

## Evidence and cleanup

Submit three case reports: intended rule, changed field, actual server effect,
evidence and proposed validation. Redact session tokens. Remove exercise accounts
and data where supported; otherwise stop the disposable project and document
its remaining state. Do not delete a shared volume without a separate reset
agreement. Restore proxy/browser settings and stop temporary services.

Source inspiration: [IU web application tasks](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-2/opgaver.md).
Use the official guide for hints appropriate to the installed version.
