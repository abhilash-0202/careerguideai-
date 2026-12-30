/** Grounded salary formatting. Never substitutes one salary for another career. */
export const formatSalaryInINR = (salary?: string | number): string => {
  if (salary === undefined || salary === null || salary === '') return 'Salary data not available';
  if (typeof salary === 'number') {
    const lakh = salary / 100000;
    return `₹${lakh % 1 === 0 ? lakh.toFixed(0) : lakh.toFixed(1)}L / year`;
  }
  const cleaned = salary.trim();
  if (!cleaned) return 'Salary data not available';
  if (cleaned.includes('$') || cleaned.toLowerCase().includes('usd')) return cleaned;
  return cleaned;
};
