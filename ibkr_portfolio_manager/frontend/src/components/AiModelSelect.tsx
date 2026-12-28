import React, { useMemo } from 'react';
import {
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Chip,
  Box,
} from '@mui/material';
import { AI_MODELS } from '../types/portfolio';
import { usePortfolioStore } from '../store/usePortfolioStore';

interface AiModelSelectProps {
  value?: string;
  onChange?: (val: string) => void;
  size?: 'small' | 'medium';
  label?: string;
  minWidth?: number;
}

export const AiModelSelect: React.FC<AiModelSelectProps> = ({
  value,
  onChange,
  size = 'small',
  label = 'AI Model',
  minWidth = 220,
}) => {
  const storeModel = usePortfolioStore((s) => s.selectedAiModel);
  const setStoreModel = usePortfolioStore((s) => s.setSelectedAiModel);

  const selected = value ?? storeModel;
  const handleChange = onChange ?? setStoreModel;

  const modelExists = useMemo(() => AI_MODELS.some((m) => m.value === selected), [selected]);

  return (
    <FormControl size={size} sx={{ minWidth }}>
      <InputLabel>{label}</InputLabel>
      <Select
        label={label}
        value={modelExists ? selected : AI_MODELS[0].value}
        onChange={(e) => handleChange(String(e.target.value))}
      >
        {AI_MODELS.map((m) => (
          <MenuItem key={m.value} value={m.value}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '100%', justifyContent: 'space-between' }}>
              <span>{m.label}</span>
              {m.badge && (
                <Chip
                  label={m.badge}
                  size="small"
                  sx={{ height: 20, fontSize: '0.68rem' }}
                  color={m.badge === 'Default' ? 'primary' : 'default'}
                  variant="outlined"
                />
              )}
            </Box>
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
};
