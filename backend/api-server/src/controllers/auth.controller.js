import * as authService from "../services/auth.service.js";

export async function register(req, res, next) {

  try {

    const { name, email, password, role } = req.body;

    const user = await authService.register(name, email, password, role);

    res.json(user);

  } catch (err) {
    next(err);
  }

}

export async function login(req, res, next) {

  try {

    const { email, password } = req.body;

    const result = await authService.login(email, password);

    res.json(result);

  } catch (err) {
    next(err);
  }

}
