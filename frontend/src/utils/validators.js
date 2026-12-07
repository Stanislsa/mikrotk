/**
 * Form Validators
 * Common validation functions
 */

/**
 * Required field validator
 */
export function required(value) {
  if (value == null || value === '') {
    return 'Ce champ est requis';
  }
  return null;
}

/**
 * Email validator
 */
export function email(value) {
  if (!value) return null;
  
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(value)) {
    return 'Adresse email invalide';
  }
  return null;
}

/**
 * Min length validator
 */
export function minLength(min) {
  return function(value) {
    if (!value) return null;
    
    if (value.length < min) {
      return `Ce champ doit contenir au moins ${min} caractères`;
    }
    return null;
  };
}

/**
 * Max length validator
 */
export function maxLength(max) {
  return function(value) {
    if (!value) return null;
    
    if (value.length > max) {
      return `Ce champ ne peut pas dépasser ${max} caractères`;
    }
    return null;
  };
}

/**
 * Pattern validator
 */
export function pattern(regex, message) {
  return function(value) {
    if (!value) return null;
    
    if (!regex.test(value)) {
      return message || 'Format invalide';
    }
    return null;
  };
}

/**
 * IP address validator
 */
export function ipAddress(value) {
  if (!value) return null;
  
  const ipv4Regex = /^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$/;
  const ipv6Regex = /^(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$/;
  
  if (!ipv4Regex.test(value) && !ipv6Regex.test(value)) {
    return 'Adresse IP invalide';
  }
  return null;
}

/**
 * Port validator
 */
export function port(value) {
  if (!value) return null;
  
  const port = parseInt(value, 10);
  if (isNaN(port) || port < 1 || port > 65535) {
    return 'Port invalide (1-65535)';
  }
  return null;
}

/**
 * URL validator
 */
export function url(value) {
  if (!value) return null;
  
  try {
    new URL(value);
    return null;
  } catch {
    return 'URL invalide';
  }
}

/**
 * Number validator
 */
export function number(value) {
  if (!value) return null;
  
  if (isNaN(Number(value))) {
    return 'Ce champ doit être un nombre';
  }
  return null;
}

/**
 * Min value validator
 */
export function min(min) {
  return function(value) {
    if (!value) return null;
    
    const num = Number(value);
    if (isNaN(num) || num < min) {
      return `La valeur doit être au moins ${min}`;
    }
    return null;
  };
}

/**
 * Max value validator
 */
export function max(max) {
  return function(value) {
    if (!value) return null;
    
    const num = Number(value);
    if (isNaN(num) || num > max) {
      return `La valeur ne peut pas dépasser ${max}`;
    }
    return null;
  };
}

/**
 * Compose multiple validators
 */
export function compose(...validators) {
  return function(value) {
    for (const validator of validators) {
      const error = validator(value);
      if (error) return error;
    }
    return null;
  };
}
