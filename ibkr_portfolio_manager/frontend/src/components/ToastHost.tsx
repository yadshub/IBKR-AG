import React from 'react';
import { Alert, Snackbar, Stack } from '@mui/material';
import { usePortfolioStore } from '../store/usePortfolioStore';

export const ToastHost: React.FC = () => {
  const toasts = usePortfolioStore((s) => s.toasts);
  const dismissToast = usePortfolioStore((s) => s.dismissToast);
  const current = toasts[0];

  if (!current) return null;

  return (
    <Stack sx={{ position: 'fixed', bottom: 20, left: 20, zIndex: 2500 }}>
      <Snackbar
        key={current.id}
        open
        autoHideDuration={4200}
        onClose={(_, reason) => {
          if (reason === 'clickaway') return;
          dismissToast(current.id);
        }}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
      >
        <Alert
          onClose={() => dismissToast(current.id)}
          severity={current.severity}
          variant="filled"
          sx={{ borderRadius: 3, minWidth: 260, boxShadow: 4 }}
        >
          {current.message}
        </Alert>
      </Snackbar>
    </Stack>
  );
};
