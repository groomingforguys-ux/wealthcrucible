export const formatINR = (val: number) => '₹' + Math.round(val).toLocaleString('en-IN');
