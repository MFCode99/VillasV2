// product.ref is the unique key. When two catalogues share a supplier reference,
// the second one is stored as REF~~catalogue; people should only see REF.
export function displayRef(ref) { return String(ref ?? '').split('~~')[0] }
