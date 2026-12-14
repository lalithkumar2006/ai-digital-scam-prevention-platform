import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { ShieldCheck, UserPlus } from 'lucide-react';
import { AlertBox, Button, Card, CardContent, Input, Label } from '@/components/ui/primitives';
import { useAuth } from '@/context/AuthContext';
import { extractErrorMessage } from '@/lib/utils';

const registerSchema = z
  .object({
    full_name: z.string().min(2, 'Full name is required').max(120),
    email: z.string().email('Enter a valid email address'),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .regex(/[A-Z]/, 'Include at least one uppercase letter')
      .regex(/[0-9]/, 'Include at least one number'),
    confirm_password: z.string(),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  });

type RegisterValues = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const { register: registerAccount } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterValues) => {
    setError(null);
    try {
      await registerAccount(values.full_name, values.email, values.password);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, 'Registration failed'));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#050B18] cyber-grid p-4">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-2 text-white font-bold text-lg">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-cyan-500 shadow-cyber">
              <ShieldCheck className="h-6 w-6 text-white" />
            </div>
            AEGISSCAM AI
          </Link>
          <p className="text-xs text-slate-400">Create a protected analyst/user account</p>
        </div>

        <Card>
          <CardContent className="p-6 space-y-4">
            {error && <AlertBox variant="error">{error}</AlertBox>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label htmlFor="full_name">Full Name</Label>
                <Input id="full_name" placeholder="Alex Mercer" {...register('full_name')} />
                {errors.full_name && (
                  <p className="mt-1 text-xs text-rose-400">{errors.full_name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="email">Email Address</Label>
                <Input id="email" type="email" placeholder="alex@domain.com" {...register('email')} />
                {errors.email && <p className="mt-1 text-xs text-rose-400">{errors.email.message}</p>}
              </div>

              <div>
                <Label htmlFor="password">Password</Label>
                <Input id="password" type="password" placeholder="Min 8 chars, 1 uppercase, 1 digit" {...register('password')} />
                {errors.password && (
                  <p className="mt-1 text-xs text-rose-400">{errors.password.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="confirm_password">Confirm Password</Label>
                <Input id="confirm_password" type="password" placeholder="Repeat password" {...register('confirm_password')} />
                {errors.confirm_password && (
                  <p className="mt-1 text-xs text-rose-400">{errors.confirm_password.message}</p>
                )}
              </div>

              <Button type="submit" className="w-full" disabled={isSubmitting}>
                <UserPlus className="h-4 w-4" />
                {isSubmitting ? 'Creating Account...' : 'Create Account'}
              </Button>
            </form>

            <p className="text-center text-xs text-slate-400">
              Already registered?{' '}
              <Link to="/login" className="text-cyan-400 hover:underline font-medium">
                Sign in
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
